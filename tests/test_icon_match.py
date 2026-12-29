"""ทดสอบโหมดจำรูป (offline ล้วน — ไอคอนและหน้าจอสร้างขึ้นเอง ไม่ใช้รูปจากเกม)."""

import os
import random
import tempfile
import unittest

from poe_price.capture import Capture
from poe_price.client import parse_item_response, parse_response
from poe_price.config import AppConfig
from poe_price.icon_match import CELL, COARSE, Grid, IconLibrary, IconTemplate, _background, find_grids, match_grid, shrink
from poe_price.icon_scan import (
    IconRow, crop, detect_roman_tier, fmt_compact, icon_index, pick_grids,
    resolve_tiered_prices, scan_icons,
)
from poe_price.icons import IconStore, allowed, cell_shape, download
from poe_price.models import PriceEntry, PriceSnapshot


def make_icon(key, w=1, h=1, seed=0):
    """ไอคอนสุ่ม: ก้อนสีขนาด 4px บนพื้นใส (ขอบใส 4px ให้เห็นพื้นหลังช่อง)."""
    rnd = random.Random(seed)
    pw, ph = w * CELL, h * CELL
    blocks = {}
    px = bytearray()
    for y in range(ph):
        for x in range(pw):
            if 4 <= x < pw - 4 and 4 <= y < ph - 4:
                b = blocks.setdefault((x // 4, y // 4), [rnd.randrange(256) for _ in range(3)])
                px += bytes((*b, 255))
            else:
                px += b"\0\0\0\0"
    return IconTemplate(key, w, h, bytes(px))


class Screen:
    """หน้าจอจำลอง: พื้นมืด + ตารางเส้นน้ำตาล + ของในช่อง."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(bytes((10, 12, 14, 255)) * (w * h))

    def rect(self, x, y, w, h, bgr):
        for j in range(y, y + h):
            self.px[(j * self.w + x) * 4:(j * self.w + x + w) * 4] = bytes((*bgr, 255)) * w

    def grid(self, x, y, cols, rows, items=()):
        for icon, i, j in items:
            self.rect(x + i * CELL, y + j * CELL, icon.w * CELL, icon.h * CELL, (52, 6, 6))
        for i in range(cols + 1):
            self.rect(x + i * CELL, y, 1, rows * CELL + 1, (30, 52, 62))
        for j in range(rows + 1):
            self.rect(x, y + j * CELL, cols * CELL + 1, 1, (30, 52, 62))
        for icon, i, j in items:
            self.paste(icon, x + i * CELL, y + j * CELL)

    def paste(self, icon, x, y):
        pw = icon.w * CELL
        for j in range(icon.h * CELL):
            for i in range(pw):
                s = (j * pw + i) * 4
                if icon.pixels[s + 3]:
                    d = ((y + j) * self.w + x + i) * 4
                    self.px[d:d + 3] = icon.pixels[s:s + 3]

    @property
    def pixels(self):
        return bytes(self.px)


class TestFindGrids(unittest.TestCase):
    def test_finds_two_grids_at_different_offsets(self):
        s = Screen(900, 520)
        s.grid(21, 40, 12, 9)
        s.grid(450, 75, 12, 5)
        grids = find_grids(s.pixels, s.w, s.h)
        self.assertEqual({(g.cols, g.rows) for g in grids}, {(12, 9), (12, 5)})
        for g in grids:
            want = (21, 40) if g.rows == 9 else (450, 75)
            self.assertLessEqual(abs(g.x - want[0]), 1)
            self.assertLessEqual(abs(g.y - want[1]), 1)

    def test_measures_real_pitch_when_scale_is_slightly_off(self):
        # ขนาดหน้าต่างคลาดเล็กน้อย -> ช่องห่างกัน 32.3px แทน 32 ช่องท้ายต้องไม่เหลื่อม
        s = Screen(520, 260)
        for i in range(13):
            s.rect(round(30 + i * 32.3), 40, 1, 162, (30, 52, 62))
        for j in range(6):
            s.rect(30, round(40 + j * 32.3), 389, 1, (30, 52, 62))
        (grid,) = find_grids(s.pixels, s.w, s.h)
        self.assertEqual((grid.cols, grid.rows), (12, 5))
        x, y = grid.cell(11, 4)
        self.assertLessEqual(abs(x - (30 + 11 * 32.3)), 1.5)
        self.assertLessEqual(abs(y - (40 + 4 * 32.3)), 1.5)

    def test_no_grid_on_plain_or_noisy_screen(self):
        plain = Screen(400, 300)
        self.assertEqual(find_grids(plain.pixels, 400, 300), [])
        noise = random.Random(1).randbytes(400 * 300 * 4)
        self.assertEqual(find_grids(noise, 400, 300), [])

    def test_finds_8x5_grid_on_brown_terrain_with_gold_frame_and_dim_top(self):
        s = Screen(500, 320)
        s.rect(0, 0, 500, 320, (24, 32, 52))  # พื้นดินสีน้ำตาลอุ่นนอกกล่อง
        x0, y0 = 60, 50
        s.rect(x0 - 3, y0 - 3, 8 * CELL + 7, 5 * CELL + 7, (40, 130, 180))  # กรอบทองนอก
        s.rect(x0 - 1, y0 - 1, 8 * CELL + 3, 5 * CELL + 3, (2, 2, 2))
        items = [(make_icon(f"orb{k}", seed=k), 0, k) for k in range(5)]
        s.grid(x0, y0, 8, 5, items)
        s.rect(x0, y0, 8 * CELL + 1, 2, (3, 3, 3))  # ขอบบนมืดจากเงากรอบ
        (grid,) = find_grids(s.pixels, s.w, s.h)
        self.assertEqual((grid.cols, grid.rows), (8, 5))
        self.assertLessEqual(abs(grid.x - x0), 1)
        self.assertLessEqual(abs(grid.y - y0), 1)
        self.assertLess(abs(grid.pitch_x - CELL), 0.2)
        self.assertLess(abs(grid.pitch_y - CELL), 0.2)

    def test_finds_fully_occupied_8x5_grids(self):
        x0, y0 = 60, 50
        # (a) เต็ม 8x5 ด้วยของ 1x1 (ไม่มีช่องว่าง)
        small_icons = [make_icon(f"s{k}", seed=200 + k) for k in range(4)]
        s1 = Screen(450, 300)
        items1 = [(small_icons[(i + j) % len(small_icons)], i, j) for i in range(8) for j in range(5)]
        s1.grid(x0, y0, 8, 5, items1)
        (g1,) = find_grids(s1.pixels, s1.w, s1.h)
        self.assertEqual((g1.cols, g1.rows), (8, 5))
        self.assertLessEqual(abs(g1.x - x0), 1.5)
        self.assertLessEqual(abs(g1.y - y0), 1.5)
        hits1 = match_grid(s1.pixels, s1.w, s1.h, g1, IconLibrary(small_icons))
        self.assertEqual(len(hits1), 40)

        # (b) เต็ม 8x5 ด้วยของใหญ่ 2x3 + 2x2 (ไม่มีเส้นคั่นด้านในตัวไอเทม)
        big_icons = [make_icon(f"a{k}", 2, 3, seed=300 + k) for k in range(4)]
        big_icons += [make_icon(f"h{k}", 2, 2, seed=310 + k) for k in range(4)]
        items2 = [(big_icons[k], k * 2, 0) for k in range(4)] + [(big_icons[4 + k], k * 2, 3) for k in range(4)]
        s2 = Screen(450, 300)
        for icon, i, j in items2:
            s2.rect(x0 + i * CELL, y0 + j * CELL, icon.w * CELL, icon.h * CELL, (28, 3, 3))
        for i in range(0, 9, 2):
            s2.rect(x0 + i * CELL, y0, 1, 5 * CELL + 1, (30, 52, 62))
        for j in (0, 3, 5):
            s2.rect(x0, y0 + j * CELL, 8 * CELL + 1, 1, (30, 52, 62))
        for icon, i, j in items2:
            s2.paste(icon, x0 + i * CELL, y0 + j * CELL)
        (g2,) = find_grids(s2.pixels, s2.w, s2.h)
        self.assertEqual((g2.cols, g2.rows), (8, 5))
        self.assertLessEqual(abs(g2.x - x0), 1.5)
        self.assertLessEqual(abs(g2.y - y0), 3.5)
        hits2 = match_grid(s2.pixels, s2.w, s2.h, g2, IconLibrary(big_icons))
        self.assertEqual({h.icons[0] for h in hits2}, {ic.key for ic in big_icons})

    def test_background_rejects_brown_terrain_and_keeps_item_tints(self):
        for terrain in ((24, 32, 52), (13, 15, 37)):
            s = Screen(CELL, CELL)
            s.rect(0, 0, CELL, CELL, terrain)
            self.assertIsNone(_background(s.pixels, s.w, 0, 0))
        for tint in ((28, 2, 2), (3, 3, 43), (28, 10, 8)):
            s = Screen(CELL, CELL)
            s.rect(0, 0, CELL, CELL, tint)
            self.assertEqual(_background(s.pixels, s.w, 0, 0), tint)

    def test_refine_ignores_gold_framed_ritual_columns(self):
        x0, y0 = 30, 40
        items = [(make_icon(f"omen{i}_{j}", seed=400 + i * 10 + j), i, j) for i in range(3) for j in range(6)]
        s = Screen(460, 280)
        s.grid(x0, y0, 12, 6, items)
        gold = (40, 130, 180)
        for i in range(3):
            for j in range(6):
                cx, cy = x0 + i * CELL, y0 + j * CELL
                for rect in ((cx + 1, cy + 1, CELL - 2, 2), (cx + 1, cy + CELL - 3, CELL - 2, 2),
                             (cx + 1, cy + 1, 2, CELL - 2), (cx + CELL - 3, cy + 1, 2, CELL - 2)):
                    s.rect(*rect, gold)
        (grid,) = find_grids(s.pixels, s.w, s.h)
        self.assertEqual((grid.cols, grid.rows), (12, 6))
        self.assertLessEqual(abs(grid.x - x0), 1.0)
        self.assertLess(abs(grid.pitch_x - CELL), 0.15)


class TestMatchGrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.icons = [make_icon(f"small{n}", seed=n) for n in range(6)]
        cls.icons += [make_icon(f"armour{n}", 2, 3, seed=50 + n) for n in range(3)]
        cls.library = IconLibrary(cls.icons)

    def scan(self, items, library=None):
        s = Screen(440, 260)
        s.grid(20, 30, 12, 6, items)
        hits = match_grid(s.pixels, s.w, s.h, Grid(20, 30, 12, 6), library or self.library)
        return {((h.x - 20) // CELL, (h.y - 30) // CELL): h.icons for h in hits}

    def test_identifies_single_and_multi_cell_items(self):
        found = self.scan([(self.icons[2], 0, 0), (self.icons[7], 1, 0), (self.icons[4], 5, 4)])
        self.assertEqual(found, {(0, 0): ("small2",), (1, 0): ("armour1",), (5, 4): ("small4",)})

    def test_unknown_item_is_not_guessed(self):
        self.assertEqual(self.scan([(make_icon("stranger", seed=999), 3, 3)]), {})

    def test_empty_cells_give_nothing(self):
        self.assertEqual(self.scan([]), {})

    def test_three_digit_stack_number_does_not_hide_item(self):
        icon = self.icons[3]
        s = Screen(440, 260)
        s.grid(20, 30, 12, 6, [(icon, 0, 0)])
        s.rect(22, 32, 17, 9, (255, 255, 255))  # แทนเลข 460 มุมซ้ายบน
        hits = match_grid(s.pixels, s.w, s.h, Grid(20, 30, 12, 6), self.library)
        self.assertEqual([h.icons for h in hits], [(icon.key,)])

    def test_reserved_item_with_gold_frame_and_badge(self):
        """ของที่จองไว้ใน Ritual: กรอบทองรอบช่อง + ตราวงกลมมุมขวาล่าง."""
        icon = self.icons[5]
        s = Screen(440, 260)
        s.grid(20, 30, 12, 6, [(icon, 4, 2)])
        x, y = 20 + 4 * CELL, 30 + 2 * CELL
        gold = (40, 130, 180)
        for rect in ((x + 1, y + 1, 30, 2), (x + 1, y + 29, 30, 2), (x + 1, y + 1, 2, 30), (x + 29, y + 1, 2, 30),
                     (x + 20, y + 20, 11, 11)):
            s.rect(*rect, gold)
        hits = match_grid(s.pixels, s.w, s.h, Grid(20, 30, 12, 6), self.library)
        self.assertEqual([h.icons for h in hits], [(icon.key,)])

    def test_near_identical_icons_are_reported_together(self):
        base = self.icons[0]
        twin = IconTemplate("twin", 1, 1, base.pixels)
        found = self.scan([(base, 0, 0)], IconLibrary([*self.icons, twin]))
        self.assertEqual(set(found[0, 0]), {"small0", "twin"})

    def test_dark_icon_recovered_under_bright_ritual_frame(self):
        # Dim art extends into the frame, unlike the transparent 4px margins in make_icon.
        def dark_icon(seed):
            rng = random.Random(seed)
            pixels = bytearray()
            for y in range(CELL):
                for x in range(CELL):
                    if (x - 15)**2 + (y - 16)**2 < 15**2 and x + y <= 45 and x - y < 19:
                        v = rng.randrange(12, 58)
                        pixels.extend((v // 2, v, v + 10, 255))
                    else:
                        pixels.extend(bytes(4))
            return IconTemplate(str(seed), 1, 1, bytes(pixels))

        known = dark_icon(243)
        library = IconLibrary([known, *self.icons])
        for icon, expected in ((known, [(known.key,)]), (dark_icon(932), [])):
            s = Screen(90, 90)
            s.grid(20, 20, 1, 1, [(icon, 0, 0)])
            for dx, dy, w, h in ((0, 0, 32, 3), (0, 29, 32, 3), (0, 0, 3, 32),
                                  (29, 0, 3, 32), (20, 20, 11, 11)):
                s.rect(20 + dx, 20 + dy, w, h, (50, 160, 225))
            hits = match_grid(s.pixels, s.w, s.h, Grid(20, 20, 1, 1), library)
            self.assertEqual([h.icons for h in hits], expected)

    def test_offset_of_two_pixels_is_tolerated(self):
        s = Screen(440, 260)
        s.grid(20, 30, 12, 6, [(self.icons[1], 2, 2)])
        hits = match_grid(s.pixels, s.w, s.h, Grid(22, 29, 12, 6), self.library)
        self.assertEqual([h.icons for h in hits], [("small1",)])

    def test_thin_hollow_icon_matched_at_two_pixel_offset(self):
        px = bytearray()
        for y in range(CELL):
            for x in range(CELL):
                dist = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5
                # วงแหวน/โค้งสีม่วงเส้นบาง 2px (จำลอง Omen แบบวงกลมเปิดล่าง)
                if 10.0 <= dist <= 12.0 and y <= 23:
                    px.extend((235, 110, 215, 255))
                else:
                    px.extend(b"\0\0\0\0")
        ring = IconTemplate("thin_ring", 1, 1, bytes(px))
        s = Screen(440, 260)
        s.grid(20, 30, 12, 6, [(ring, 2, 3)])
        hits = match_grid(s.pixels, s.w, s.h, Grid(18, 30, 12, 6), IconLibrary([*self.icons, ring]))
        self.assertEqual([h.icons for h in hits], [("thin_ring",)])

    def test_more_identical_icons_than_the_shortlist_are_all_reported(self):
        base = self.icons[0]
        twins = [IconTemplate(f"twin{n}", 1, 1, base.pixels) for n in range(12)]
        library = IconLibrary([*self.icons, *twins])
        self.assertEqual(set(self.scan([(base, 0, 0)], library)[0, 0]), {"small0", *(t.key for t in twins)})
        self.assertEqual(len(library), len(self.icons) + len(twins))

    def test_large_item_whose_art_hides_its_first_cell(self):
        for w, h in ((2, 3), (2, 1)):
            icon = make_icon("hider", w, h, seed=77)
            px = bytearray(icon.pixels)
            rnd = random.Random(5)
            for y in range(0, CELL, 4):
                for x in range(0, CELL, 4):
                    block = bytes((rnd.randrange(256), rnd.randrange(256), rnd.randrange(256), 255)) * 4
                    for k in range(4):
                        at = ((y + k) * w * CELL + x) * 4
                        px[at:at + 16] = block
            icon = IconTemplate("hider", w, h, bytes(px))
            found = self.scan([(icon, 3, 2), (self.icons[1], 8, 0)], IconLibrary([*self.icons, icon]))
            self.assertEqual(found, {(3, 2): ("hider",), (8, 0): ("small1",)}, (w, h))

    def test_item_in_a_grid_flush_with_the_screen_edge(self):
        for x, y in ((0, 0), (640 - 12 * CELL - 1, 360 - 5 * CELL - 1)):
            with self.subTest(x=x, y=y):
                s = Screen(640, 360)
                s.grid(x, y, 12, 5, [(self.icons[0], 0, 0), (self.icons[1], 11, 4)])
                hits = match_grid(s.pixels, s.w, s.h, Grid(x, y, 12, 5), self.library)
                self.assertEqual({(h.x, h.y, h.icons) for h in hits},
                                 {(x, y, (self.icons[0].key,)),
                                  (x + 11 * CELL, y + 4 * CELL, (self.icons[1].key,))})


class TestShrink(unittest.TestCase):
    def test_is_the_floored_block_mean(self):
        rnd = random.Random(9)
        for step in (2, 4):
            w, h = 3 * step, 2 * step
            for px in (rnd.randbytes(w * h * 4), bytes((255,)) * (w * h * 4)):
                want = bytes(
                    sum(px[((y + dy) * w + x + dx) * 4 + c] for dy in range(step) for dx in range(step))
                    // step ** 2
                    for y in range(0, h, step) for x in range(0, w, step) for c in range(4))
                self.assertEqual(shrink(px, w, h, step), want)


class TestIconPrices(unittest.TestCase):
    def row(self, *entries):
        return IconRow(0, 0, 1, 1, tuple(str(i) for i in range(len(entries))), entries, 1.0)

    def test_single_price(self):
        self.assertEqual(self.row(PriceEntry(2.0, 600.0, 50.0)).price("divine"), (2.0, True))

    def test_shared_icon_shows_lowest_and_unsure(self):
        r = self.row(PriceEntry(2.0, 600.0), PriceEntry(0.5, 150.0))
        self.assertEqual(r.price("exalted"), (150.0, False))

    def test_shared_icon_with_similar_price_is_sure(self):
        self.assertEqual(self.row(PriceEntry(1.0, 1.0), PriceEntry(1.1, 1.1)).price("divine"), (1.0, True))

    def test_no_market_data(self):
        none = PriceEntry(0.0, 0.0, has_market_data=False)
        self.assertIsNone(self.row(none).price("divine"))
        self.assertEqual(self.row(none, PriceEntry(1.0, 1.0)).price("divine"), (1.0, False))

    def test_fmt_compact_stays_short(self):
        cases = {134054: "134k", 414.9: "415", 29.14: "29.1", 1.5: "1.5", 0.123: "0.12", 0.0003: "<.01"}
        for value, text in cases.items():
            self.assertEqual(fmt_compact(value), text)

    def test_index_groups_by_icon_and_uses_unique_bases(self):
        e = lambda v, icon: PriceEntry(v, v, v, icon=icon)  # noqa: E731
        snap = PriceSnapshot(
            prices={"chaos orb": e(1, "c"), "perfect chaos orb": e(9, "c"), "indigon": e(2, "i"),
                    "no picture": PriceEntry(1, 1, 1)},
            keys_by_length={},
            variants={"indigon|magus tiara": e(2, "i"), "indigon|runemastered": e(29, "i")})
        index = icon_index(snap)
        self.assertEqual(set(index["c"]), {"chaos orb", "perfect chaos orb"})
        self.assertEqual(set(index["i"]), {"indigon|magus tiara", "indigon|runemastered"})
        self.assertEqual(set(index), {"c", "i"})


class TestIconLinks(unittest.TestCase):
    def test_exchange_and_unique_responses_keep_icon(self):
        ex = parse_response('{"items":[{"id":"a","name":"Chaos Orb","image":"u1"}],'
                            '"lines":[{"id":"a","primaryValue":1}]}')
        self.assertEqual(ex["chaos orb"].icon, "u1")
        un = parse_item_response('{"lines":[{"name":"Indigon","baseType":"Tiara","icon":"u2","primaryValue":1}]}')
        self.assertEqual({e.icon for e in un.values()}, {"u2"})

    def test_only_two_https_hosts_are_allowed(self):
        self.assertTrue(allowed("https://assets.poe.ninja/a.webp"))
        self.assertTrue(allowed("https://web.poecdn.com/a.png"))
        for bad in ("http://web.poecdn.com/a.png", "https://evil.com/a.png", "file:///c:/a.png",
                    "https://web.poecdn.com.evil.com/a.png", "https://web.poecdn.com@evil.com/a.png"):
            self.assertFalse(allowed(bad))
            with self.assertRaises(ValueError):
                download(bad)

    def test_cell_shape(self):
        for size, want in {(47, 47): (1, 1), (94, 141): (2, 3), (47, 189): (1, 4), (188, 47): (4, 1),
                           (108, 108): (1, 1), (80, 80): (1, 1), (212, 420): (2, 4), (316, 212): (3, 2)}.items():
            self.assertEqual(cell_shape(*size), want)


class TestIconStore(unittest.TestCase):
    URL = "https://assets.poe.ninja/x.webp"

    def data(self):
        px = make_icon("x", seed=3).pixels
        return bytes((1, 1)) + px + shrink(px, CELL, CELL, CELL // COARSE)

    def test_downloads_once_then_reads_from_disk(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return b"raw"

        with tempfile.TemporaryDirectory() as folder:
            urls = [self.URL, self.URL, "https://evil.com/x.png"]
            self.assertEqual(len(IconStore(folder, fetch, lambda raw: self.data()).load(urls)), 1)
            self.assertEqual(len(IconStore(folder, fetch, lambda raw: self.data()).load(urls)), 1)
        self.assertEqual(calls, [self.URL])

    def test_failed_and_corrupt_files_are_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            def broken(url):
                raise OSError("offline")

            store = IconStore(folder, broken, lambda raw: self.data())
            self.assertEqual(len(store.load([self.URL])), 0)
            self.assertEqual(store.failed, 1)
            with open(store._path(self.URL), "wb") as f:
                f.write(b"\x01\x01half")
            self.assertEqual(len(IconStore(folder, lambda u: b"", lambda raw: self.data()).load([self.URL])), 1)


class TestScanIcons(unittest.TestCase):
    def test_crop(self):
        s = Screen(6, 4)
        s.rect(2, 1, 2, 2, (1, 2, 3))
        c = crop(Capture(s.pixels, 6, 4), 2, 1, 2, 2)
        self.assertEqual(c.pixels, bytes((1, 2, 3, 255)) * 4)

    def test_pick_grids_keeps_best_fitting_cell_size(self):
        ritual = (Grid(10, 10, 12, 9, 32.0, 32.0), None, 1.0)
        ritual_wrong_scale = (Grid(10, 10, 12, 9, 31.5, 31.6), None, 0.975)
        bag_partial = (Grid(500, 10, 7, 5, 32.4, 32.4), None, 1.0)
        bag = (Grid(488, 10, 12, 5, 32.0, 32.0), None, 0.975)
        picked = pick_grids([ritual, bag_partial, ritual_wrong_scale, bag])
        self.assertEqual({id(p) for p in picked}, {id(ritual), id(bag)})

    def test_pick_grids_prefers_accurate_8col_grid_over_wrong_scale_9col(self):
        box_good = (Grid(100, 100, 8, 5, 32.0, 32.0), None, 1.0)
        box_bad_scale = (Grid(90, 100, 9, 5, 31.2, 31.8), None, 0.975)
        bag_full = (Grid(500, 100, 12, 5, 32.05, 32.02), None, 1.0)
        bag_partial = (Grid(510, 100, 4, 5, 32.0, 32.0), None, 1.0)
        picked = pick_grids([box_bad_scale, box_good, bag_partial, bag_full])
        self.assertEqual({id(p) for p in picked}, {id(box_good), id(bag_full)})

    def test_blank_screen_has_no_grid(self):
        s = Screen(640, 360)
        self.assertEqual(scan_icons(Capture(s.pixels, 640, 360), IconLibrary(), {}), (0, []))


class TestTieredIcons(unittest.TestCase):
    def _cell(self, size, bars=(), gold_badge=False, blob=False):
        s = Screen(size, size)
        s.rect(0, 0, size, size, (28, 3, 3))
        if gold_badge:
            s.rect(round(size * 0.65), round(size * 0.62), round(size * 0.30), round(size * 0.30), (40, 140, 210))
        if blob:
            s.rect(round(size * 0.72), round(size * 0.68), round(size * 0.16), round(size * 0.20), (240, 240, 240))
        bar_w = max(2, round(size * 0.035))
        bar_h = round(size * 0.20)
        top = round(size * 0.68)
        for bx in bars:
            s.rect(round(size * bx), top, bar_w, bar_h, (240, 240, 240))
        return Capture(s.pixels, size, size)

    def test_detect_roman_tier_distinguishes_tier1_ii_iii_and_gold_badge(self):
        for size in (53, 70):
            self.assertEqual(detect_roman_tier(self._cell(size), 0, 0, size, size), 1)
            self.assertEqual(detect_roman_tier(self._cell(size, bars=(0.76, 0.85)), 0, 0, size, size), 2)
            self.assertEqual(detect_roman_tier(self._cell(size, bars=(0.70, 0.79, 0.88)), 0, 0, size, size), 3)
            self.assertIsNone(detect_roman_tier(self._cell(size, gold_badge=True), 0, 0, size, size))
            self.assertIsNone(detect_roman_tier(self._cell(size, bars=(0.82,)), 0, 0, size, size))
            self.assertIsNone(detect_roman_tier(self._cell(size, blob=True), 0, 0, size, size))

    def test_resolve_tiered_prices_narrows_greater_and_perfect_only_for_tiered_groups(self):
        for base in ("exalted orb", "chaos orb", "regal orb", "orb of transmutation", "orb of augmentation"):
            with self.subTest(base=base):
                group = {
                    base: PriceEntry(0.0028, 1.0, 0.048),
                    f"greater {base}": PriceEntry(0.0147, 5.2, 0.253),
                    f"perfect {base}": PriceEntry(2.74, 980.0, 47.1),
                }
                self.assertEqual(set(resolve_tiered_prices(self._cell(70), 0, 0, 70, 70, group)), {base})
                self.assertEqual(
                    set(resolve_tiered_prices(self._cell(70, bars=(0.76, 0.85)), 0, 0, 70, 70, group)),
                    {f"greater {base}"},
                )
                self.assertEqual(
                    set(resolve_tiered_prices(self._cell(70, bars=(0.70, 0.79, 0.88)), 0, 0, 70, 70, group)),
                    {f"perfect {base}"},
                )
                self.assertEqual(
                    set(resolve_tiered_prices(self._cell(70, gold_badge=True), 0, 0, 70, 70, group)),
                    set(group),
                )

        runes = {
            "ancient rune of blades": PriceEntry(0.004, 1.4, 0.07),
            "ancient rune of dueling": PriceEntry(0.009, 3.2, 0.15),
        }
        self.assertEqual(set(resolve_tiered_prices(self._cell(70), 0, 0, 70, 70, runes)), set(runes))


class TestIconKeyConfig(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "config.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return AppConfig.load(path)

    def test_default_and_conflict_with_old_settings(self):
        self.assertEqual(self.load("{}").icon_key, "F3")
        old = self.load('{"toggle_key": "F3", "currency_key": "F10"}')
        self.assertEqual((old.toggle_key, old.currency_key, old.icon_key), ("F3", "F10", "F11"))


if __name__ == "__main__":
    unittest.main()
