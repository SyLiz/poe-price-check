"""Exercise Win32 callbacks without moving/clicking the user's mouse."""

import unittest
from unittest.mock import Mock, patch

from poe_price import tray


class TrayTests(unittest.TestCase):
    def setUp(self):
        self.dispatch = Mock()
        self.notify = self.enterContext(patch.object(tray, "_notify", return_value=1))
        self.icon = tray.Tray(self.dispatch)
        self.addCleanup(self.icon.close)

    def event(self, message, param):
        return self.icon._window_proc(self.icon.hwnd, message, 1, param)

    def test_mouse_input_no_longer_dismisses_prices(self):
        with patch.object(tray, "_default", return_value=0):
            self.event(0xFF, 0)  # WM_INPUT
            self.event(0x201, 0)  # WM_LBUTTONDOWN
            self.event(0x204, 0)  # WM_RBUTTONDOWN
        self.dispatch.assert_not_called()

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
        self.icon.close()
        self.assertEqual(self.notify.call_args.args[0], 2)
        self.assertIsNone(self.icon.hwnd)
