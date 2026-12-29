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
            for command, action in [(1, "settings"), (2, "refresh"), (3, "toggle_overlay"), (4, "quit"), (0, None)]:
                self.dispatch.reset_mock()
                track.return_value = command
                self.event(tray._TRAY, 0x205)
                if action:
                    self.dispatch.assert_called_once_with(action)
                else:
                    self.dispatch.assert_not_called()

    def test_overlay_hidden_checks_menu_item_and_updates_tooltip(self):
        self.icon.hide_key = "F9"
        with patch.object(tray, "_foreground"), patch.object(tray, "_cursor", return_value=True), \
                patch.object(tray, "_track", return_value=0), patch.object(tray, "_append") as append:
            self.event(tray._TRAY, 0x205)
            item3 = [c.args for c in append.call_args_list if c.args[2] == 3][0]
            self.assertEqual((item3[1], item3[3]), (0, "ซ่อน overlay\tF9"))

            append.reset_mock()
            self.notify.reset_mock()
            self.icon.set_overlay_hidden(True)
            self.notify.assert_called_once()
            self.assertEqual(self.notify.call_args.args[0], 1)
            self.assertIn("ซ่อน overlay อยู่", self.icon.data.tip)

            self.event(tray._TRAY, 0x205)
            item3 = [c.args for c in append.call_args_list if c.args[2] == 3][0]
            self.assertEqual((item3[1], item3[3]), (tray._MF_CHECKED, "ซ่อน overlay\tF9"))

            self.icon.set_overlay_hidden(False)
            self.assertNotIn("ซ่อน overlay อยู่", self.icon.data.tip)

    def test_explorer_restart_and_shutdown(self):
        self.event(self.icon._restart, 0)
        self.assertEqual(self.notify.call_count, 2)
        self.icon.close()
        self.assertEqual(self.notify.call_args.args[0], 2)
        self.assertIsNone(self.icon.hwnd)
