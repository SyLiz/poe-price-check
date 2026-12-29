"""Price labels and button gestures without real mouse input."""

import tempfile
import unittest
from ctypes import wintypes as w
from pathlib import Path
from unittest.mock import Mock, patch

from poe_price import floating
from poe_price.app import App
from poe_price.clip_price import fmt_stack
from poe_price.config import AppConfig
from poe_price.matcher import MatchResult
from poe_price.models import PriceEntry
from poe_price.ocr.base import OcrLine, OcrResult, OcrWord
from poe_price.scan import ScanRow, scan_lines


class LabelTests(unittest.TestCase):
    def test_specials_share_price_row_layout(self):
        labels = ("3x Chaos Orb", "5x Random Currency", "Unique Belt", "ไอเทมยูนิคที่พบได้ยาก")
        lines = tuple(OcrLine(name, (OcrWord(name, 100, 60 * i, 180, 20),))
                      for i, name in enumerate(labels))
        repo = Mock()
        repo.match.return_value = MatchResult("chaos orb", PriceEntry(1, 1, 1))
        rows = scan_lines(repo, OcrResult(lines))
        items = App.__new__(App)._rows_to_items(rows, (50, 20, 800, 800), "chaos")
        self.assertEqual([it.unit for it in items], ["chaos", "mirror", "mageblood", "mageblood"])
        self.assertEqual([it.text for it in items[1:]], ["5x", "Mageblood", "Mageblood"])
        for i, item in enumerate(items):
            self.assertEqual((item.row_left, item.x, item.y), (150, 368, 30 + 60 * i))

    def test_thai_reward_has_same_belt_and_label_as_english(self):
        app = App.__new__(App)
        repo = Mock()
        def overlay(text):
            line = OcrLine(text, (OcrWord(text, 30, 40, 160, 20),))
            rows = scan_lines(repo, OcrResult((line,)))
            return app._rows_to_items(rows, None, "chaos")[0]

        belt = overlay("ไอเทมยูนิคที่พบได้ยาก")
        self.assertEqual(belt, overlay("Rare Unique Item"))
        self.assertEqual((belt.unit, belt.text), ("mageblood", "Mageblood"))
        repo.match.assert_not_called()

    def test_unit_rounding_and_small_values(self):
        self.assertEqual(fmt_stack(5.91, 3), "6 (2 each)")
        self.assertEqual(fmt_stack(3.45, 3), "3.6 (1.2 each)")
        self.assertEqual(fmt_stack(30, 3), "30 (10 each)")
        self.assertEqual(fmt_stack(1000, 1), "1,000")
        self.assertEqual(fmt_stack(0.000003, 3), "0.000003 (0.000001 each)")

    def test_green_uses_unrounded_stack_total_in_selected_currency(self):
        def row(name, count, ex, chaos):
            line = OcrLine(name, (OcrWord(name, 100, 120, 160, 25),))
            return ScanRow(line, count, MatchResult(name, PriceEntry(1, ex, chaos)))

        rows = [row("Cyclonic Alloy", 1, 5.9, 0.8),
                row("Glassblower's Bauble", 3, 1.97, 0.16),
                row("Regal Orb", 3, 1.96, 0.1)]
        app = App.__new__(App)
        items = app._rows_to_items(rows, (50, 20, 800, 800), "exalted")
        self.assertEqual([i.text for i in items], ["5.9", "6 (2 each)", "6 (2 each)"])
        self.assertEqual([i.color for i in items], ["#ffffff", "#45ff76", "#ffffff"])
        self.assertEqual(items[0].row_left, 150)
        self.assertEqual(app._rows_to_items(rows, None, "chaos")[0].color, "#45ff76")
        self.assertEqual(app._rows_to_items(rows[:1], None, "chaos")[0].color, "#ffffff")


class ButtonTests(unittest.TestCase):
    def test_position_and_setting_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "config.json")
            AppConfig(floating_button=False, button_position=(-300, 20)).save(path)
            cfg = AppConfig.load(path)
            self.assertFalse(cfg.floating_button)
            self.assertEqual(cfg.button_position, (-300, 20))
            Path(path).write_text('{"button_position":[true, "20"]}')
            self.assertIsNone(AppConfig.load(path).button_position)
            self.assertTrue(AppConfig.load(path).floating_button)

    def test_monitor_bounds(self):
        work = w.RECT(-800, 0, 0, 600)
        self.assertEqual(floating._clamp(-900, -90, work), (-800, 0))
        self.assertEqual(floating._clamp(200, 800, work), (-48, 552))

    def test_drag_saves_only_on_release_and_never_scans(self):
        b = floating.FloatingButton.__new__(floating.FloatingButton)
        b.hwnd = 1
        b.position = (100, 100)
        b.dispatch, b.moved = Mock(), Mock()
        b._place = lambda pos: setattr(b, "position", pos)
        b.dragging = False
        b.press = (110, 110, *b.position)
        with patch.object(floating, "_stop_timer"), patch.object(floating, "_invalidate"), \
                patch.object(floating, "_onscreen", side_effect=lambda p: p):
            b._drag(170, 120, False)
            b.moved.assert_not_called()
            b._drag(180, 130, True)
            b.moved.assert_called_once_with((170, 120))
            b.dispatch.assert_not_called()
            b.press = (180, 130, *b.position)
            b._drag(182, 129, True)
            b.dispatch.assert_called_once_with("toggle")
            self.assertEqual(b._proc(1, 0x21, 0, 0), 3)
            b._proc(1, 0x205, 0, 0)
            b.dispatch.assert_called_with("icons")

    def test_set_visible_hides_and_restores_without_stealing_focus(self):
        b = floating.FloatingButton.__new__(floating.FloatingButton)
        b.hwnd = 1
        b.position = (100, 100)
        b.press = (110, 110, 100, 100)
        b.dragging = True
        b._place = Mock()
        with patch.object(floating, "_stop_timer") as stop, patch.object(floating, "_show") as show:
            b.set_visible(False)
            stop.assert_called_once_with(1, 1)
            self.assertIsNone(b.press)
            self.assertFalse(b.dragging)
            show.assert_called_once_with(1, floating._SW_HIDE)

            show.reset_mock()
            b.set_visible(True)
            show.assert_called_once_with(1, floating._SW_SHOWNOACTIVATE)
            b._place.assert_called_once_with((100, 100))
