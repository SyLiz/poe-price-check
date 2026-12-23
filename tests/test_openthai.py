"""Offline tests. The real models and third-party dictionary stay out of git."""

import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.request import Request

import numpy as np

from poe_price.capture import Capture
from poe_price.models import PriceEntry
from poe_price.ocr import OcrResult, thai_assets
from poe_price.ocr.openthai import ItemNames, OpenThaiEngine, _decode, _regions
from poe_price.scan import scan_lines


class Labels(unittest.TestCase):
    def setUp(self):
        self.names = ItemNames({"Example": "กิ่งไม้", "Other": "กิ่งใหม่",
                                "Uncut Skill Gem": "หินสกิลหยาบ", "Orb": "Orb"})

    def test_tones_spaces_english_and_stack(self):
        self.assertEqual(self.names.parse("2× กิ่ง ไม้"), (2, "Example"))
        self.assertEqual(self.names.parse("1xกิ่งใหม่"), (1, "Other"))
        self.assertEqual(self.names.parse("6X Orb"), (6, "Orb"))
        for text in ("1x กงไม", "1x กิ่ง", "0x กิ่งไม้", "x กิ่งไม้", "Orb", "2x Orb x3"):
            self.assertIsNone(self.names.parse(text))
        self.assertIsNone(ItemNames({"A": "ชื่อ", "B": "ชื่อ"}).parse("1x ชื่อ"))

    def test_exact_gem_level_required(self):
        self.assertEqual(self.names.parse("1x หินสกิลหยาบ (เลเวล 19)"), (1, "Uncut Skill Gem Level 19"))
        for suffix in ("", " เลเวล 1 9", " (เลเวล 10", " เลเวล 19.5"):
            self.assertIsNone(self.names.parse("1x หินสกิลหยาบ" + suffix))

    def test_low_confidence_retries_and_missing_price_never_guesses(self):
        engine = OpenThaiEngine.__new__(OpenThaiEngine)
        engine.names = self.names
        engine._boxes = Mock(return_value=[(2, 4, 35, 14), (2, 20, 35, 30)])
        engine._read = Mock(side_effect=[("1x กิ่งใหม่", .80), ("2x กิ่งไม้", .99),
                                        ("3x กิ่งใหม่", .72), ("3x กิ่งใหม่", .88)])
        ocr = engine.recognize(Capture(bytes(6400), 40, 40))
        self.assertEqual(len(ocr.lines), 1)
        self.assertEqual(ocr.lines[0].bbox, (2, 4, 33, 10))
        repo = SimpleNamespace(snapshot=SimpleNamespace(prices={"example rare": PriceEntry(9, 22)}))
        self.assertFalse(scan_lines(repo, ocr)[0].matched)
        repo.snapshot.prices["example"] = PriceEntry(2, 5)
        self.assertEqual(scan_lines(repo, ocr)[0].total_exalted, 10)

    def test_english_fallback(self):
        engine = OpenThaiEngine.__new__(OpenThaiEngine)
        engine._boxes = Mock(return_value=[])
        engine.windows = Mock()
        engine.windows.recognize.return_value = OcrResult(())
        image = Capture(bytes(400), 10, 10)
        self.assertEqual(engine.recognize(image).lines, ())
        engine.windows.recognize.assert_called_once_with(image)

    def test_ctc_and_separate_rows(self):
        scores = np.eye(3)[[1, 1, 0, 1, 2, 2, 0]]
        self.assertEqual(_decode(scores, ["", "ก", "ข"]), ("กกข", 1.))
        heat = np.zeros((64, 96))
        heat[5:13, 4:70] = 1
        heat[24:33, 1:80] = 1
        self.assertEqual(sorted(_regions(heat)), [(1, 24, 80, 33), (4, 5, 70, 13)])


class Assets(unittest.TestCase):
    def test_integrity_and_offline_cache(self):
        raw = b"sample data"
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(thai_assets, "data_dir", return_value=folder), \
                patch.object(thai_assets, "_FILES", {"th.json": ("https://example.org", digest)}), \
                patch.object(thai_assets, "build_opener") as opener:
            fetch = opener.return_value.open
            fetch.side_effect = [io.BytesIO(raw), io.BytesIO(b"bad")]
            self.assertEqual(thai_assets.load_assets()["th.json"], raw)
            self.assertEqual(thai_assets.load_assets()["th.json"], raw)
            fetch.assert_called_once()
            file = next(Path(folder).rglob("th.json"))
            file.write_bytes(b"modified")
            with self.assertRaises(RuntimeError):
                thai_assets.load_assets()
            self.assertEqual(file.read_bytes(), b"modified")

    def test_redirect_is_limited_to_model_host(self):
        handler = thai_assets._ModelRedirect()
        request = Request("https://huggingface.co/example")
        for url in ("http://cdn.hf.co/a", "https://cdn.hf.co.example.org/", "https://example.org/"):
            self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, url))
        other = Request("https://raw.githubusercontent.com/example")
        self.assertIsNone(handler.redirect_request(other, None, 302, "", {}, "https://cdn.hf.co/test"))
