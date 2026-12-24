"""เทสต์ของพิเศษ/มุกปั่น ๆ (specials) — จับชื่อกว้าง ๆ ให้เป็นไอคอนเฉพาะ."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poe_price.specials import match_special


class TestSpecials(unittest.TestCase):
    def test_random_currency_to_mirror(self):
        s = match_special("5x Random Currency")
        self.assertIsNotNone(s)
        self.assertEqual(s.icon, "mirror")

    def test_unique_variants_to_mageblood(self):
        for name in ("Rare Unique Item", "Unique Belt"):
            with self.subTest(name=name):
                s = match_special(name)
                self.assertIsNotNone(s)
                self.assertEqual(s.icon, "mageblood")

    def test_substring_and_ocr_noise(self):
        # เจอเป็น substring กลางบรรทัด + มีอักขระแปลกจาก OCR ก็ยังจับได้
        self.assertIsNotNone(match_special(">> 5x  Random-Currency <<"))

    def test_thai_rare_unique_uses_english_belt(self):
        for label in ("ไอเทมยูนิคที่พบได้ยาก", "ไอเทม ยูนิค ที่พบได้ยาก", "ไอเทมยูนิคทีพบได้ยาก",
                      "1x เข็มขัดยูนิค"):
            with self.subTest(label=label):
                self.assertEqual(match_special(label), match_special("Rare Unique Item"))
        for label in ("ไอเทมยูนิค", "ไอเทมยูนิคที่พบได้ง่าย", "1x โลหะหลากสี"):
            self.assertIsNone(match_special(label))

    def test_jewellery_has_no_special_icon(self):
        for label in ("Unique Jewellery", "Unique Jewelry", "เครื่องประดับยูนิค",
                      "1x เครื่องประดับยูนิค", "1x Greater Jeweller’s Orb"):
            with self.subTest(label=label):
                self.assertIsNone(match_special(label))

    def test_normal_item_is_none(self):
        self.assertIsNone(match_special("Chaos Orb"))
        self.assertIsNone(match_special("Prismatic Alloy"))


if __name__ == "__main__":
    unittest.main()
