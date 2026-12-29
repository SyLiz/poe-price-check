"""Small, non-activating scan button independent of the click-through price canvas."""

import ctypes as c
from ctypes import wintypes as w

from .win32 import (_bind, _create, _cursor, _default, _destroy, _instance, _register,
                    _unregister, _user, _WindowClass, _WNDPROC)

_NAME = "SyLiz.PoePriceCheck.ScanButton"
_SIZE = 48
_DRAG_THRESHOLD = 5
_NOACTIVATE = 0x08000000
_TOOLWINDOW = 0x80
_TOPMOST = 0x08
_POPUP = 0x80000000
_gdi = c.WinDLL("gdi32")


class _Monitor(c.Structure):
    _fields_ = [("size", w.DWORD), ("screen", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]


class _Paint(c.Structure):
    _fields_ = [("dc", w.HDC), ("erase", w.BOOL), ("rect", w.RECT),
                ("restore", w.BOOL), ("update", w.BOOL), ("reserved", w.BYTE * 32)]


_monitor = _bind(_user, "MonitorFromPoint", w.HMONITOR, w.POINT, w.DWORD)
_info = _bind(_user, "GetMonitorInfoW", w.BOOL, w.HMONITOR, c.POINTER(_Monitor))
_position = _bind(_user, "SetWindowPos", w.BOOL, w.HWND, w.HWND, c.c_int, c.c_int,
                  c.c_int, c.c_int, w.UINT)
_load_cursor = _bind(_user, "LoadCursorW", w.HANDLE, w.HINSTANCE, c.c_void_p)
_set_region = _bind(_user, "SetWindowRgn", w.BOOL, w.HWND, w.HANDLE, w.BOOL)
_region = _bind(_gdi, "CreateEllipticRgn", w.HANDLE, c.c_int, c.c_int, c.c_int, c.c_int)
_delete = _bind(_gdi, "DeleteObject", w.BOOL, w.HANDLE)
_brush = _bind(_gdi, "CreateSolidBrush", w.HBRUSH, w.DWORD)
_fill = _bind(_gdi, "FillRgn", w.BOOL, w.HDC, w.HANDLE, w.HBRUSH)
_begin = _bind(_user, "BeginPaint", w.HDC, w.HWND, c.POINTER(_Paint))
_end = _bind(_user, "EndPaint", w.BOOL, w.HWND, c.POINTER(_Paint))
_draw = _bind(_user, "DrawIconEx", w.BOOL, w.HDC, c.c_int, c.c_int, w.HICON,
              c.c_int, c.c_int, w.UINT, w.HBRUSH, w.UINT)
_invalidate = _bind(_user, "InvalidateRect", w.BOOL, w.HWND, c.c_void_p, w.BOOL)
_set_timer = _bind(_user, "SetTimer", w.WPARAM, w.HWND, w.WPARAM, w.UINT, c.c_void_p)
_stop_timer = _bind(_user, "KillTimer", w.BOOL, w.HWND, w.WPARAM)
_down = _bind(_user, "GetAsyncKeyState", w.SHORT, c.c_int)
_show = _bind(_user, "ShowWindow", w.BOOL, w.HWND, c.c_int)
_SW_HIDE = 0
_SW_SHOWNOACTIVATE = 4


def _clamp(x, y, work):
    return (max(work.left, min(x, work.right - _SIZE)),
            max(work.top, min(y, work.bottom - _SIZE)))


def _onscreen(position):
    x, y = position or (0, 0)
    monitor = _monitor(w.POINT(x + _SIZE // 2, y + _SIZE // 2), 2)  # nearest monitor
    info = _Monitor(size=c.sizeof(_Monitor))
    if not _info(monitor, c.byref(info)):
        return 20, 200
    if position is None:
        x = info.work.right - _SIZE - 24
        y = (info.work.bottom + info.work.top - _SIZE) // 2
    return _clamp(x, y, info.work)


class FloatingButton:
    def __init__(self, icon, position, dispatch, moved):
        self.icon, self.dispatch, self.moved = icon, dispatch, moved
        self.position = _onscreen(position)
        self.press = None
        self.dragging = False
        self._callback = _WNDPROC(self._proc)
        instance = _instance(None)
        wc = _WindowClass(proc=self._callback, instance=instance, name=_NAME,
                          cursor=_load_cursor(None, 32649))  # IDC_HAND
        if not _register(c.byref(wc)):
            raise c.WinError(c.get_last_error())
        self.hwnd = _create(_NOACTIVATE | _TOOLWINDOW | _TOPMOST, _NAME, "PoE Price Check • Scan",
                            _POPUP, *self.position, _SIZE, _SIZE, None, None, instance, None)
        if not self.hwnd:
            error = c.WinError(c.get_last_error())
            _unregister(_NAME, instance)
            raise error
        shape = _region(0, 0, _SIZE, _SIZE)
        if not _set_region(self.hwnd, shape, False):
            _delete(shape)  # Windows takes ownership only on success.
        self._place(self.position)

    def _place(self, position):
        self.position = position
        # HWND_TOPMOST, SWP_SHOWWINDOW | SWP_NOACTIVATE
        _position(self.hwnd, -1, *position, _SIZE, _SIZE, 0x50)

    def set_visible(self, visible: bool) -> None:
        """ซ่อน/แสดงปุ่มลอยโดยไม่แย่งโฟกัสจากเกม."""
        if not self.hwnd:
            return
        if not visible:
            if self.press:
                _stop_timer(self.hwnd, 1)
                self.press = None
                self.dragging = False
            _show(self.hwnd, _SW_HIDE)
        else:
            _show(self.hwnd, _SW_SHOWNOACTIVATE)
            self._place(self.position)

    def _paint(self, hwnd):
        paint = _Paint()
        dc = _begin(hwnd, c.byref(paint))
        try:
            # Outer rim, gold ring, dark centre. COLORREF is 0xBBGGRR.
            for inset, color in ((0, 0x12100F), (2, 0x88D9FF if self.press else 0x508FBF),
                                 (4, 0x28221C)):
                ring = _region(inset, inset, _SIZE - inset, _SIZE - inset)
                brush = _brush(color)
                _fill(dc, ring, brush)
                _delete(brush)
                _delete(ring)
            _draw(dc, 8, 9 if self.press else 8, self.icon, 32, 32, 0, None, 3)
        finally:
            _end(hwnd, c.byref(paint))

    def _drag(self, x, y, released):
        start_x, start_y, left, top = self.press
        dx, dy = x - start_x, y - start_y
        if max(abs(dx), abs(dy)) >= _DRAG_THRESHOLD:
            self.dragging = True
        if self.dragging:
            pos = _onscreen((left + dx, top + dy))
            if pos != self.position:
                self._place(pos)
        if released:
            _stop_timer(self.hwnd, 1)
            self.press = None
            _invalidate(self.hwnd, None, False)
            if self.dragging:
                self.moved(self.position)
            else:
                self.dispatch("toggle")
            self.dragging = False

    def _proc(self, hwnd, msg, wp, lp):
        if msg == 0x21:  # WM_MOUSEACTIVATE: accept the click but keep PoE in front.
            return 3
        if msg == 0x0F:  # WM_PAINT
            self._paint(hwnd)
            return 0
        if msg == 0x201:  # WM_LBUTTONDOWN
            point = w.POINT()
            if _cursor(c.byref(point)):
                self.press = (point.x, point.y, *self.position)
                # A non-foreground window cannot rely on SetCapture outside its bounds.
                _set_timer(hwnd, 1, 12, None)
                _invalidate(hwnd, None, False)
            return 0
        if msg in (0x202, 0x113) and self.press:  # button up or drag timer
            point = w.POINT()
            if _cursor(c.byref(point)):
                self._drag(point.x, point.y, msg == 0x202 or not (_down(1) & 0x8000))
            return 0
        if msg == 0x205 and not self.press:  # WM_RBUTTONUP
            self.dispatch("icons")
            return 0
        if msg == 0x7E and getattr(self, "hwnd", None):  # WM_DISPLAYCHANGE
            self._place(_onscreen(self.position))
        return _default(hwnd, msg, wp, lp)

    def close(self):
        if self.hwnd:
            _stop_timer(self.hwnd, 1)
            _destroy(self.hwnd)
            _unregister(_NAME, _instance(None))
            self.hwnd = None
            self._callback = None
