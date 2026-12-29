"""Windows tray icon and menu on the Tk thread."""

from __future__ import annotations

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path

from .win32 import (_bind, _create, _cursor, _default, _destroy, _instance, _register,
                    _unregister, _user, _WindowClass, _WNDPROC)

_shell = c.WinDLL("shell32", use_last_error=True)
_TRAY = 0x8001  # WM_APP + 1
_CLASS_NAME = "SyLiz.PoePriceCheck.Tray"
_MENU = {1: ("ตั้งค่า", "settings"), 2: ("อัปเดตราคา", "refresh"),
         3: ("ซ่อน overlay", "toggle_overlay"), 4: ("ปิดโปรแกรม", "quit")}
_MF_CHECKED = 0x8
_MF_SEPARATOR = 0x800
_TIP_NORMAL = "PoE Price Check • คลิกเพื่อตั้งค่า • คลิกขวาเปิดเมนู"
_TIP_HIDDEN = "PoE Price Check (ซ่อน overlay อยู่) • คลิกเพื่อตั้งค่า • คลิกขวาเปิดเมนู"


class _NotifyIcon(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("hwnd", w.HWND), ("uid", w.UINT), ("flags", w.UINT),
        ("message", w.UINT), ("icon", w.HICON), ("tip", w.WCHAR * 128),
        ("state", w.DWORD), ("state_mask", w.DWORD), ("info", w.WCHAR * 256),
        ("version", w.UINT), ("title", w.WCHAR * 64), ("info_flags", w.DWORD),
        ("guid", c.c_byte * 16), ("balloon", w.HICON),
    ]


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
_post = _bind(_user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class Tray:
    def __init__(self, dispatch, hide_key: str = ""):
        self.dispatch = dispatch
        self.hide_key = hide_key
        self.overlay_hidden = False
        self.button = None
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
                                    tip=_TIP_NORMAL)
            self._add()
        except Exception:
            self.close()
            raise

    def _add(self):
        if not _notify(0, c.byref(self.data)):  # NIM_ADD
            print("[tray] Windows could not add the notification icon")

    def set_overlay_hidden(self, hidden: bool) -> None:
        """อัปเดตสถานะซ่อน overlay (เครื่องหมายถูกในเมนู + tooltip บน taskbar)."""
        self.overlay_hidden = bool(hidden)
        self.data.tip = _TIP_HIDDEN if self.overlay_hidden else _TIP_NORMAL
        if self.icon and self.hwnd:
            _notify(1, c.byref(self.data))  # NIM_MODIFY

    def _menu(self):
        pos = w.POINT()
        if not _cursor(c.byref(pos)):
            return
        menu = _create_menu()
        if not menu:
            return
        try:
            for key, (label, action) in _MENU.items():
                if key == 4:
                    _append(menu, _MF_SEPARATOR, 0, None)
                flags = _MF_CHECKED if action == "toggle_overlay" and self.overlay_hidden else 0
                text = f"{label}\t{self.hide_key}" if action == "toggle_overlay" and self.hide_key else label
                _append(menu, flags, key, text)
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
        return _default(hwnd, msg, wp, lp)

    def close(self):
        if not self._callback:
            return
        if self.button:
            self.button.close()
            self.button = None
        if self.icon:
            _notify(2, c.byref(self.data))  # NIM_DELETE
            _free_icon(self.icon)
            self.icon = None
        if self.hwnd:
            _destroy(self.hwnd)
            self.hwnd = None
        _unregister(_CLASS_NAME, self._instance)
        self._callback = None
