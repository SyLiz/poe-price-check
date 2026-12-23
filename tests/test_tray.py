"""Exercise Win32 callbacks without moving/clicking the user's mouse."""

import ctypes as c
import unittest
from unittest.mock import Mock, patch

from poe_price import tray


class TrayTests(unittest.TestCase):
    def test_button_down_ignores_motion_release_and_wheel(self):
        packet = tray._MouseInput()

        def read(_handle, _command, data, size, header):
            c.memmove(data, c.byref(packet), c.sizeof(packet))
            return c.sizeof(packet)

        with patch.object(tray, "_read", side_effect=read):
            for flags in (0, 2, 8, 32, 128, 512, 0x400, 0x800):
                packet.buttons = flags
                self.assertFalse(tray._button_down(0))
            for flags in (1, 4, 16, 64, 256):
                packet.buttons = flags
                self.assertTrue(tray._button_down(0))
            packet.header.kind = 1
            self.assertFalse(tray._button_down(0))

    def setUp(self):
        self.dispatch = Mock()
        self.notify = self.enterContext(patch.object(tray, "_notify", return_value=1))
        self.devices = self.enterContext(patch.object(tray, "_devices", return_value=1))
        self.icon = tray.Tray(self.dispatch)
        self.addCleanup(self.icon.close)

    def event(self, message, param):
        return self.icon._window_proc(self.icon.hwnd, message, 1, param)

    def test_only_first_press_while_armed_is_sent(self):
        with patch.object(tray, "_default", return_value=0), \
                patch.object(tray, "_button_down", return_value=True) as down:
            self.event(tray._WM_INPUT, 0)
            down.assert_not_called()
            self.icon.watch_clicks(True)
            self.icon.watch_clicks(True)
            self.event(tray._WM_INPUT, 0)
            self.event(tray._WM_INPUT, 0)
            self.dispatch.assert_called_once_with("dismiss")
            self.assertFalse(self.icon.watching)
            self.assertEqual(self.devices.call_count, 2)

    def test_floating_button_click_does_not_also_dismiss(self):
        self.icon.button = Mock()
        self.icon.watch_clicks(True)
        with patch.object(tray, "_default", return_value=0), \
                patch.object(tray, "_button_down", return_value=True):
            self.icon.button.pointer_over.return_value = True
            self.event(tray._WM_INPUT, 0)
            self.dispatch.assert_not_called()
            self.assertTrue(self.icon.watching)
            self.icon.button.pointer_over.return_value = False
            self.event(tray._WM_INPUT, 0)
            self.dispatch.assert_called_once_with("dismiss")

    def test_click_opens_settings_and_right_click_selects_command(self):
        self.event(tray._TRAY, 0x202)
        self.dispatch.assert_called_once_with("settings")
        with patch.object(tray, "_foreground"), patch.object(tray, "_cursor", return_value=True), \
                patch.object(tray, "_track") as track:
            for command, action in [(1, "settings"), (2, "refresh"), (3, "dismiss"), (4, "quit"), (0, None)]:
                self.dispatch.reset_mock()
                track.return_value = command
                self.event(tray._TRAY, 0x205)
                if action:
                    self.dispatch.assert_called_once_with(action)
                else:
                    self.dispatch.assert_not_called()

    def test_explorer_restart_and_shutdown(self):
        self.event(self.icon._restart, 0)
        self.assertEqual(self.notify.call_count, 2)
        self.icon.watch_clicks(True)
        self.icon.close()
        self.assertEqual(self.notify.call_args.args[0], 2)
        self.assertFalse(self.icon.watching)
        self.assertIsNone(self.icon.hwnd)
