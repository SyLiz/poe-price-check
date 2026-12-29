"""เทสต์การซ่อนราคาเอง (ไม่เปิดหน้าต่างจริง — ใช้นาฬิกาจำลองแทน Tk)."""

import json
import os
import queue
import tempfile
import unittest
from unittest.mock import Mock, patch

from poe_price import hotkeys

from poe_price.app import App
from poe_price.config import AppConfig
from poe_price.icon_scan import IconRow
from poe_price.models import PriceEntry


class FakeRoot:
    def __init__(self):
        self.now, self.jobs, self._next = 0, {}, 0

    def after(self, ms, fn):
        self._next += 1
        self.jobs[self._next] = (self.now + ms, fn)
        return self._next

    def after_cancel(self, job):
        self.jobs.pop(job, None)

    def winfo_screenwidth(self):
        return 1920

    def advance(self, seconds):
        self.now += round(seconds * 1000)
        for job, (due, fn) in sorted(self.jobs.items()):
            if due <= self.now and job in self.jobs:
                del self.jobs[job]
                fn()


class FakeOverlay:
    def __init__(self):
        self.root, self.items = FakeRoot(), []

    def render(self, items):
        self.items = items

    def clear(self):
        self.items = []


class Quote:
    quantity = 1
    title, note, trade = "Divine Orb", None, False

    def total(self, unit):
        return 1.0


def make_app(auto_hide):
    app = App.__new__(App)  # ข้าม __init__ (เปิด Tk + repository จริง)
    app.config = AppConfig(auto_hide=auto_hide)
    app.config.save = lambda *a: None
    app.overlay = FakeOverlay()
    app._running, app._settings_event = True, None
    app.queue = queue.Queue()
    app._status = lambda text: None
    app._popup = app._icon_rows = app._last_rows = app._hide_timer = None
    app._showing = app._busy = False
    app.repo = Mock(league_epoch=0)
    app._icon_timer = None
    return app


ROWS = [IconRow(100, 100, 52, 52, ("divine orb",), (PriceEntry(1, 300, 30),), 0.95)]


class AutoHideTests(unittest.TestCase):
    def test_movement_clears_rows_icons_and_clipboard_before_timeout(self):
        for mode in ("show", "show_icons", "popup"):
            with self.subTest(mode=mode):
                app = make_app(30)
                app.repo = Mock(league_epoch=0)
                app._icon_timer = None
                if mode == "popup":
                    app._popup = {"quote": Quote(), "trade": None, "pos": (5, 5)}
                    app._render_popup()
                else:
                    app._handle(mode, (0, [] if mode == "show" else (1, ROWS)))
                self.assertTrue(app._showing)
                with patch("poe_price.app.movement_pressed", return_value=True) as pressed:
                    app._poll()
                    app._poll()
                    pressed.assert_called_once()
                self.assertFalse(app._showing)
                self.assertFalse(app.overlay.items)
                self.assertIsNone(app._hide_timer)
                self.assertIsNone(app._popup)
                self.assertIsNone(app._icon_rows)
                self.assertIsNone(app._last_rows)

    def test_movement_without_timeout_and_opt_out(self):
        app = make_app(0)
        with patch("poe_price.app.movement_pressed", return_value=True) as pressed:
            app._poll()
            pressed.assert_not_called()
            app._show_icons(1, ROWS)
            app._poll()
            self.assertFalse(app.overlay.items)
            app.config.hide_on_wasd = False
            app._show_icons(1, ROWS)
            app._poll()
            pressed.assert_called_once()
            self.assertTrue(app.overlay.items)

    def test_only_wasd_while_game_in_front(self):
        with patch("poe_price.capture.game_in_foreground", return_value=False) as foreground, \
                patch.object(hotkeys, "_key_state") as state:
            self.assertFalse(hotkeys.movement_pressed())
            state.assert_not_called()
            foreground.return_value = True
            state.return_value = 1  # low bit alone is a stale key press
            self.assertFalse(hotkeys.movement_pressed())
            self.assertEqual([call.args[0] for call in state.call_args_list], list(map(ord, "WASD")))
            for key in "WASD":
                state.side_effect = lambda vk: -32768 if vk == ord(key) else 0
                self.assertTrue(hotkeys.movement_pressed())

    def test_click_does_not_cancel_scan(self):
        app = make_app(0)
        app._busy = True
        app._icon_timer = None
        app.repo = Mock(league_epoch=0)
        with patch("poe_price.capture.game_in_foreground", return_value=True), \
                patch.object(hotkeys, "_key_state", side_effect=lambda vk: -32768 if vk in (1, 2) else 0):
            app._poll()
            app.queue.put(("show_icons", (0, (1, ROWS))))
            app._poll()
            self.assertTrue(app.overlay.items)
            self.assertTrue(app._showing)

    def test_movement_during_scan_drops_late_results_then_allows_next_scan(self):
        for action in ("show", "show_icons", "scan_failed"):
            app = make_app(0)
            app._icon_timer = None
            app.repo = Mock(league_epoch=0)
            app._busy = True
            app._status = Mock()
            with patch("poe_price.app.movement_pressed", return_value=True):
                app._poll()
            app._handle("scan_progress", "loading")
            app._handle(action, (0, (1, ROWS)))
            self.assertFalse(app._busy)
            self.assertFalse(app._showing)
            app._status.assert_not_called()
            app._handle("show_icons", (0, (1, ROWS)))
            self.assertTrue(app._showing)

    def test_icon_prices_disappear_after_set_time(self):
        app = make_app(30)
        app._show_icons(1, ROWS)
        app.overlay.root.advance(29)
        self.assertTrue(app.overlay.items)
        app.overlay.root.advance(1)
        self.assertEqual((app.overlay.items, app._showing, app._icon_rows), ([], False, None))

    def test_zero_keeps_prices_until_dismissed(self):
        app = make_app(0)
        app._show_icons(1, ROWS)
        app.overlay.root.advance(3600)
        self.assertTrue(app.overlay.items)
        app._handle("dismiss", None)
        self.assertEqual(app.overlay.items, [])

    def test_changing_currency_restarts_countdown(self):
        app = make_app(10)
        app._show_icons(1, ROWS)
        app.overlay.root.advance(9)
        app._cycle_currency()
        app.overlay.root.advance(9)
        self.assertTrue(app.overlay.items)
        app.overlay.root.advance(1)
        self.assertEqual(app.overlay.items, [])

    def test_manual_hide_cancels_timer(self):
        app = make_app(10)
        app._show_icons(1, ROWS)
        app._handle("dismiss", None)
        self.assertEqual(app.overlay.root.jobs, {})

    def test_rescan_replaces_labels_and_restarts_timeout(self):
        for action in ("toggle", "icons"):
            app = make_app(10)
            app._show_icons(1, ROWS)
            app.overlay.root.advance(9)
            app._handle(action, None)
            self.assertFalse(app.overlay.items)
            self.assertIsNone(app._icon_rows)
            self.assertIsNone(app._hide_timer)
            with patch("poe_price.app.threading.Thread") as thread:
                app.overlay.root.advance(.08)
                expected = app._scan_once if action == "toggle" else app._icon_scan_once
                thread.assert_called_once_with(target=expected, args=(0,), daemon=True)
                thread.return_value.start.assert_called_once()
            if action == "toggle":
                app._handle("show", (0, []))
            else:
                app._handle("show_icons", (0, (1, ROWS)))
            app.overlay.root.advance(2)
            self.assertTrue(app._showing)
            app.overlay.root.advance(8)
            self.assertFalse(app._showing)

    def test_only_latest_rescan_runs_after_previous_worker(self):
        for result in ("show", "show_icons", "scan_failed"):
            app = make_app(30)
            app._busy = True
            app._toggle_icons()
            app._toggle()
            with patch("poe_price.app.threading.Thread") as thread:
                app.overlay.root.advance(1)
                thread.assert_not_called()
                app._handle(result, (0, (1, ROWS)))
                self.assertFalse(app._showing)
                app.overlay.root.advance(.08)
                thread.assert_called_once_with(target=app._scan_once, args=(0,), daemon=True)
                self.assertFalse(app._discard_scan)

    def test_movement_cancels_queued_and_delayed_scans(self):
        for busy in (True, False):
            app = make_app(30)
            app._busy = busy
            app._toggle()
            app._toggle_icons()
            with patch("poe_price.app.movement_pressed", return_value=True), \
                    patch("poe_price.app.threading.Thread") as thread:
                app._poll()
                if busy:
                    app._handle("show", (0, []))
                app.overlay.root.advance(1)
                thread.assert_not_called()
                self.assertFalse(app._showing)
                self.assertIsNone(app._pending_scan)

    def test_text_scan_prices_disappear(self):
        app = make_app(10)
        app._last_rows, app._showing = [], True
        app._render_rows()
        app.overlay.root.advance(10)
        self.assertFalse(app._showing)

    def test_popup_timer_does_not_remove_icon_prices(self):
        # กด Ctrl+C ระหว่างรอผล F7: ตัวจับเวลา 15 วิของป้ายเดิมต้องไม่ลบราคาในช่อง
        app = make_app(30)
        app._popup = {"quote": Quote(), "trade": None, "pos": (5, 5)}
        app._render_popup()
        app._show_icons(1, ROWS)
        self.assertIsNone(app._popup)
        app.overlay.root.advance(16)
        self.assertTrue(app.overlay.items)

    def test_popup_always_hides_even_when_auto_hide_off(self):
        app = make_app(0)
        app._popup = {"quote": Quote(), "trade": None, "pos": (5, 5)}
        app._render_popup()
        app.overlay.root.advance(15)
        self.assertEqual(app.overlay.items, [])

    def test_toggle_overlay_hides_and_restores_prices_status_and_button(self):
        app = make_app(30)
        app.overlay.show_status = Mock()
        app.overlay.clear_status = Mock()
        del app._status  # ใช้เมธอดจริงของ App
        button = Mock()
        app._tray = Mock(button=button)
        app._show_icons(1, ROWS)
        app.overlay.show_status.reset_mock()

        with patch("poe_price.app.threading.Thread") as thread:
            app._handle("toggle_overlay", None)
            self.assertTrue(app._overlay_hidden)
            self.assertEqual(app.overlay.items, [])
            self.assertFalse(app._showing)
            app._tray.set_overlay_hidden.assert_called_with(True)
            button.set_visible.assert_called_with(False)

            app._handle("toggle", None)
            app._handle("icons", None)
            app._status("hidden status")
            app.overlay.root.advance(1)
            thread.assert_not_called()
            app.overlay.show_status.assert_not_called()

        app._handle("toggle_overlay", None)
        self.assertFalse(app._overlay_hidden)
        app._tray.set_overlay_hidden.assert_called_with(False)
        button.set_visible.assert_called_with(True)
        app.overlay.show_status.assert_called_once()
        self.assertIn("F9", app.overlay.show_status.call_args.args[0])


class AutoHideConfigTests(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "config.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return AppConfig.load(path)

    def test_old_config_gets_default(self):
        self.assertEqual(self.load({"currency": "divine"}).auto_hide, 30)

    def test_movement_defaults_on_and_respects_saved_choice(self):
        self.assertTrue(self.load({}).hide_on_wasd)
        self.assertFalse(self.load({"hide_on_click": False}).hide_on_wasd)
        self.assertFalse(self.load({"hide_on_wasd": False}).hide_on_wasd)
        self.assertTrue(self.load({"hide_on_wasd": True, "hide_on_click": False}).hide_on_wasd)

    def test_saved_value_is_kept(self):
        self.assertEqual(self.load({"auto_hide": 0}).auto_hide, 0)


if __name__ == "__main__":
    unittest.main()
