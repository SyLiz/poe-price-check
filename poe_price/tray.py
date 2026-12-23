"""Windows notification icon and non-blocking mouse button notifications.

A hidden top-level window shares Tk's thread/message pump. Its callback only queues
actions. Raw Input is registered for the mouse only while dismissal is armed.
"""

from __future__ import annotations

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path

_user = c.WinDLL("user32", use_last_error=True)
_shell = c.WinDLL("shell32", use_last_error=True)
_kernel = c.WinDLL("kernel32", use_last_error=True)
_WNDPROC = c.WINFUNCTYPE(w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_TRAY = 0x8001  # WM_APP + 1
_WM_INPUT = 0x00FF
_MOUSE_DOWN = 0x0001 | 0x0004 | 0x0010 | 0x0040 | 0x0100  # L/R/middle/X1/X2
_CLASS_NAME = "SyLiz.PoePriceCheck.Tray"
_MENU = {1: ("ตั้งค่า", "settings"), 2: ("อัปเดตราคา", "refresh"),
         3: ("ซ่อนราคา", "dismiss"), 4: ("ปิดโปรแกรม", "quit")}


class _WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT), ("proc", _WNDPROC), ("class_extra", c.c_int),
        ("window_extra", c.c_int), ("instance", w.HINSTANCE), ("icon", w.HICON),
        ("cursor", w.HANDLE), ("background", w.HBRUSH), ("menu", w.LPCWSTR),
        ("name", w.LPCWSTR),
    ]


class _NotifyIcon(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("hwnd", w.HWND), ("uid", w.UINT), ("flags", w.UINT),
        ("message", w.UINT), ("icon", w.HICON), ("tip", w.WCHAR * 128),
        ("state", w.DWORD), ("state_mask", w.DWORD), ("info", w.WCHAR * 256),
        ("version", w.UINT), ("title", w.WCHAR * 64), ("info_flags", w.DWORD),
        ("guid", c.c_byte * 16), ("balloon", w.HICON),
    ]


class _Device(c.Structure):
    _fields_ = [("page", w.USHORT), ("usage", w.USHORT), ("flags", w.DWORD), ("hwnd", w.HWND)]


class _Header(c.Structure):
    _fields_ = [("kind", w.DWORD), ("size", w.DWORD), ("device", w.HANDLE), ("param", w.WPARAM)]


class _MouseInput(c.Structure):
    # RAWMOUSE's button union is DWORD aligned. Ignore all movement data.
    _fields_ = [("header", _Header), ("flags", w.USHORT), ("buttons", w.DWORD),
                ("unused", w.DWORD * 4)]


def _bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


_instance = _bind(_kernel, "GetModuleHandleW", w.HINSTANCE, w.LPCWSTR)
_register = _bind(_user, "RegisterClassW", w.ATOM, c.POINTER(_WindowClass))
_unregister = _bind(_user, "UnregisterClassW", w.BOOL, w.LPCWSTR, w.HINSTANCE)
_create = _bind(_user, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU, w.HINSTANCE, c.c_void_p)
_destroy = _bind(_user, "DestroyWindow", w.BOOL, w.HWND)
_default = _bind(_user, "DefWindowProcW", w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_message = _bind(_user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)
_notify = _bind(_shell, "Shell_NotifyIconW", w.BOOL, w.DWORD, c.POINTER(_NotifyIcon))
_make_icon = _bind(_user, "CreateIconFromResourceEx", w.HICON, c.c_void_p, w.DWORD,
                   w.BOOL, w.DWORD, c.c_int, c.c_int, w.UINT)
_free_icon = _bind(_user, "DestroyIcon", w.BOOL, w.HICON)
_create_menu = _bind(_user, "CreatePopupMenu", w.HMENU)
_append = _bind(_user, "AppendMenuW", w.BOOL, w.HMENU, w.UINT, w.WPARAM, w.LPCWSTR)
_track = _bind(_user, "TrackPopupMenu", w.UINT, w.HMENU, w.UINT, c.c_int, c.c_int,
               c.c_int, w.HWND, c.c_void_p)
_destroy_menu = _bind(_user, "DestroyMenu", w.BOOL, w.HMENU)
_foreground = _bind(_user, "SetForegroundWindow", w.BOOL, w.HWND)
_cursor = _bind(_user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
_post = _bind(_user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_devices = _bind(_user, "RegisterRawInputDevices", w.BOOL, c.POINTER(_Device), w.UINT, w.UINT)
_read = _bind(_user, "GetRawInputData", w.UINT, w.HANDLE, w.UINT, c.c_void_p,
              c.POINTER(w.UINT), w.UINT)


def _button_down(handle: int) -> bool:
    data = _MouseInput()
    size = w.UINT(c.sizeof(data))
    count = _read(handle, 0x10000003, c.byref(data), c.byref(size), c.sizeof(_Header))
    return count == c.sizeof(data) and data.header.kind == 0 and bool(data.buttons & _MOUSE_DOWN)


class Tray:
    def __init__(self, dispatch):
        self.dispatch = dispatch
        self.watching = False
        self.hwnd = self.icon = None
        self._restart = _message("TaskbarCreated")
        self._callback = _WNDPROC(self._window_proc)  # keep alive until DestroyWindow
        self._instance = _instance(None)
        wc = _WindowClass(proc=self._callback, instance=self._instance, name=_CLASS_NAME)
        if not _register(c.byref(wc)):
            raise c.WinError(c.get_last_error())
        try:
            self.hwnd = _create(0, _CLASS_NAME, "PoE Price Check", 0, 0, 0, 0, 0,
                                None, None, self._instance, None)
            if not self.hwnd:
                raise c.WinError(c.get_last_error())
            png = (Path(__file__).resolve().parent.parent / "img" / "divine.png").read_bytes()
            self.icon = _make_icon(png, len(png), True, 0x30000, 32, 32, 0)
            if not self.icon:
                raise c.WinError(c.get_last_error())
            self.data = _NotifyIcon(size=c.sizeof(_NotifyIcon), hwnd=self.hwnd, uid=1,
                                    flags=7, message=_TRAY, icon=self.icon,
                                    tip="PoE Price Check • คลิกเพื่อตั้งค่า • คลิกขวาเปิดเมนู")
            self._add()
        except Exception:
            self.close()
            raise

    def _add(self):
        if not _notify(0, c.byref(self.data)):  # NIM_ADD
            print("[tray] Windows could not add the notification icon")

    def watch_clicks(self, enable: bool):
        if enable == self.watching:
            return
        # Generic Desktop / Mouse. INPUTSINK observes without blocking normal clicks.
        device = _Device(1, 2, 0x100 if enable else 1, self.hwnd if enable else None)
        if _devices(c.byref(device), 1, c.sizeof(device)):
            self.watching = enable
        else:
            print(f"[tray] mouse registration error {c.get_last_error()}")

    def _menu(self):
        pos = w.POINT()
        if not _cursor(c.byref(pos)):
            return
        menu = _create_menu()
        if not menu:
            return
        try:
            for key, (label, _) in _MENU.items():
                if key == 4:
                    _append(menu, 0x800, 0, None)  # MF_SEPARATOR
                _append(menu, 0, key, label)
            _foreground(self.hwnd)
            command = _track(menu, 0x102, pos.x, pos.y, 0, self.hwnd, None)
            _post(self.hwnd, 0, 0, 0)  # WM_NULL lets Windows close the menu on click-away
            if command in _MENU:
                self.dispatch(_MENU[command][1])
        finally:
            _destroy_menu(menu)

    def _window_proc(self, hwnd, msg, wp, lp):
        if msg == _TRAY:
            if lp == 0x202:  # WM_LBUTTONUP
                self.dispatch("settings")
            elif lp == 0x205:  # WM_RBUTTONUP
                self._menu()
            return 0
        if self._restart and msg == self._restart and self.icon:
            self._add()
            return 0
        if msg == _WM_INPUT and self.watching and _button_down(lp):
            self.watch_clicks(False)
            self.dispatch("dismiss")
        return _default(hwnd, msg, wp, lp)

    def close(self):
        if not self._callback:
            return
        self.watch_clicks(False)
        if self.icon:
            _notify(2, c.byref(self.data))  # NIM_DELETE
            _free_icon(self.icon)
            self.icon = None
        if self.hwnd:
            _destroy(self.hwnd)
            self.hwnd = None
        _unregister(_CLASS_NAME, self._instance)
        self._callback = None
