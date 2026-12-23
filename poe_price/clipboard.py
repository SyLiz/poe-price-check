"""สถานะ clipboard + ตำแหน่งเมาส์ (Windows, ctypes) — อ่านอย่างเดียว.

โหมด Ctrl+C: ผู้เล่นกด Ctrl+C บนไอเทมในเกมเอง แล้วโปรแกรมเห็นว่า clipboard เปลี่ยน
จึงอ่านข้อความมาตีราคา. โปรแกรม **ไม่ส่งปุ่ม / ไม่จำลอง Ctrl+C / ไม่เขียนอะไรลง clipboard**.

- clipboard_sequence(): เลขที่ Windows เพิ่มทุกครั้งที่ clipboard เปลี่ยน — ไม่ต้องเปิด clipboard
  จึงเช็คบ่อย ๆ ได้โดยไม่กวนโปรแกรมอื่น. ตัวข้อความอ่านด้วย Tk (root.clipboard_get) บน Tk thread
- cursor_pos(): ตำแหน่งเมาส์ ไว้วางป้ายราคาข้างไอเทม
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_user32 = ctypes.windll.user32
_user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
_user32.GetClipboardSequenceNumber.argtypes = []


_user32.GetClipboardOwner.restype = wintypes.HWND
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD


def owned_by_foreground() -> bool:
    """Skip clipboard managers, other apps and unknown owners, even after Alt+Tab."""
    owner = _user32.GetClipboardOwner()
    front = _user32.GetForegroundWindow()
    if not owner or not front:
        return False
    a, b = wintypes.DWORD(), wintypes.DWORD()
    _user32.GetWindowThreadProcessId(owner, ctypes.byref(a))
    _user32.GetWindowThreadProcessId(front, ctypes.byref(b))
    return bool(a.value and a.value == b.value)


class _POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


_user32.GetCursorPos.argtypes = [ctypes.POINTER(_POINT)]
_user32.GetCursorPos.restype = wintypes.BOOL


def clipboard_sequence() -> int:
    return int(_user32.GetClipboardSequenceNumber())


def cursor_pos() -> tuple[int, int]:
    pt = _POINT()
    if not _user32.GetCursorPos(ctypes.byref(pt)):
        return (0, 0)
    return (pt.x, pt.y)
