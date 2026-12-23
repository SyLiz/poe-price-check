"""Shared pointer-sized Win32 window declarations for the Windows overlay."""

import ctypes as c
from ctypes import wintypes as w

_user = c.WinDLL("user32", use_last_error=True)
_kernel = c.WinDLL("kernel32", use_last_error=True)
_WNDPROC = c.WINFUNCTYPE(w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class _WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT), ("proc", _WNDPROC), ("class_extra", c.c_int),
        ("window_extra", c.c_int), ("instance", w.HINSTANCE), ("icon", w.HICON),
        ("cursor", w.HANDLE), ("background", w.HBRUSH), ("menu", w.LPCWSTR),
        ("name", w.LPCWSTR),
    ]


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
_cursor = _bind(_user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
