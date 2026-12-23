"""Privacy boundaries, using synthetic windows and responses only."""

import io
import unittest
from unittest.mock import Mock, patch

from poe_price import capture, clipboard, network
from poe_price.app import App
from poe_price.config import AppConfig


class PrivacyTests(unittest.TestCase):
    def test_clipboard_is_opt_in(self):
        app = App.__new__(App)
        app._running = False
        app.config = AppConfig()
        with patch.object(clipboard, "clipboard_sequence") as sequence:
            app._poll_clipboard()
            sequence.assert_not_called()
        self.assertFalse(app.config.trade_enabled)

    def test_clipboard_requires_same_process(self):
        def pid(hwnd, result):
            result._obj.value = hwnd // 10
            return 1

        user32 = Mock(GetForegroundWindow=lambda: 10, GetWindowThreadProcessId=pid)
        with patch.object(clipboard, "_user32", user32):
            for owner, expected in ((None, False), (20, False), (11, True)):
                user32.GetClipboardOwner.return_value = owner
                self.assertEqual(clipboard.owned_by_foreground(), expected)

    def test_owner_or_sequence_change_prevents_read(self):
        app = App.__new__(App)
        app._clip_seq = 3
        app.overlay = Mock()
        with patch.object(capture, "game_in_foreground", return_value=True), \
                patch.object(clipboard, "owned_by_foreground") as owner, \
                patch.object(clipboard, "clipboard_sequence", return_value=4):
            owner.return_value = False
            app._on_clipboard()
            owner.return_value = True
            app._on_clipboard()
        app.overlay.root.clipboard_get.assert_not_called()

    def test_captures_only_game_with_desktop_offset(self):
        with patch.object(capture, "_user32") as win, \
                patch.object(capture, "game_in_foreground") as game, \
                patch.object(capture, "foreground_window_rect", return_value=(40, 55, 800, 600)), \
                patch.object(capture, "screen_size", return_value=(1920, 1080)), \
                patch.object(capture, "capture_region") as grab:
            win.GetForegroundWindow.return_value = 8
            game.return_value = False
            with self.assertRaises(RuntimeError):
                capture.capture_game()
            grab.assert_not_called()
            game.return_value = True
            self.assertEqual(capture.capture_game()[1:], (40, 55))
            grab.assert_called_once_with(40, 55, 800, 600)
            win.GetForegroundWindow.side_effect = [8, 8, 9]
            with self.assertRaises(RuntimeError):
                capture.capture_game()

    def test_bounded_responses_and_no_redirects(self):
        self.assertEqual(network.read_limited(io.BytesIO(b"abc"), 3), b"abc")
        stream = io.BytesIO(b"abcdef")
        with self.assertRaises(ValueError):
            network.read_limited(stream, 3)
        self.assertEqual(stream.tell(), 4)
        self.assertIsNone(network._NoRedirect().redirect_request(None, None, 302, "", {}, ""))
