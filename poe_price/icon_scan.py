"""จำรูปทั้งหน้าจอ: ภาพ -> ย่อ -> หาตาราง -> จำไอคอน -> ราคา. ใช้กับหน้าต่างที่ไม่มีชื่อ (Ritual / ทรัพย์จากสงคราม ฯลฯ).

แยกจาก scan.py (OCR) โดยสิ้นเชิง — คนละปุ่ม คนละเส้นทาง ไม่กระทบผลของ F2.
"""

from __future__ import annotations

from dataclasses import dataclass

from .capture import Capture
from .clip_price import entry_value
from .icon_match import CELL, CELL_PER_HEIGHT, CELL_SCALES, IconLibrary, find_grids, match_grid
from .models import PriceEntry, PriceSnapshot

SAME_PRICE = 1.3  # ราคาต่างกันไม่เกินเท่านี้ ถือว่าโชว์ตัวเดียวแทนกันได้


@dataclass(frozen=True, slots=True)
class IconRow:
    """ของหนึ่งชิ้นที่จำได้ (พิกัดจอจริง). names มีหลายชื่อได้ ถ้ารูปเหมือนกัน/แยกไม่ออก."""

    x: float
    y: float
    w: float
    h: float
    names: tuple[str, ...]
    entries: tuple[PriceEntry, ...]
    score: float

    def price(self, unit: str) -> tuple[float, bool] | None:
        """(ราคาต่ำสุดที่เป็นไปได้, แน่ใจไหม). None = ไม่มีข้อมูลซื้อขาย.
        ไม่แน่ใจ = รูปนี้เป็นได้หลายอย่างที่ราคาต่างกัน -> โชว์เป็น "อย่างน้อยเท่านี้"."""
        values = [entry_value(e, unit) for e in self.entries if e.has_market_data]
        if not values:
            return None
        low, high = min(values), max(values)
        divine = [e.divine_value for e in self.entries if e.has_market_data]
        same = max(divine) <= min(divine) * SAME_PRICE or low == high
        return low, same and len(values) == len(self.entries)


def icon_index(snapshot: PriceSnapshot) -> dict[str, dict[str, PriceEntry]]:
    """ลิงก์รูป -> {ชื่อ: ราคา} ของทุกอย่างที่ใช้รูปนั้น (ยูนีคนับแยกตามฐาน)."""
    index: dict[str, dict[str, PriceEntry]] = {}
    with_bases = {key.split("|", 1)[0] for key in snapshot.variants}
    for key, entry in (*snapshot.variants.items(), *snapshot.prices.items()):
        if entry.icon and not (key in with_bases and entry.icon in index):
            index.setdefault(entry.icon, {})[key] = entry
    return index


def fmt_compact(value: float) -> str:
    """ราคาแบบสั้น ให้พอดีช่องเดียวในตาราง (ที่แคบ ใส่ทศนิยมครบไม่ได้ — ดูเลขเต็มด้วย Ctrl+C)."""
    if value >= 10_000:
        return f"{value / 1000:.0f}k"
    if value >= 100:
        return f"{value:.0f}"
    if value >= 0.01:
        return f"{value:.3g}" if value >= 1 else f"{value:.2g}"
    return "<.01"


def crop(cap: Capture, left: int, top: int, width: int, height: int) -> Capture:
    stride = cap.width * 4
    return Capture(
        b"".join(cap.pixels[(top + j) * stride + left * 4:(top + j) * stride + (left + width) * 4]
                 for j in range(height)),
        width, height)


def pick_grids(found):
    """ตารางเดียวกันอาจเจอทั้งสองขนาดช่อง -> เก็บอันที่ระยะช่องวัดได้พอดีกว่า (ใกล้ CELL)."""

    def misfit(item) -> float:
        grid = item[0]
        return abs(grid.pitch_x - CELL) + abs(grid.pitch_y - CELL)

    def box(item):
        g, _, scale = item
        return (g.x / scale, g.y / scale, (g.x + g.cols * g.pitch_x) / scale, (g.y + g.rows * g.pitch_y) / scale)

    # จัดกลุ่มตามความพอดีของระยะช่องก่อน (ขั้นละ 0.35px) เพื่อให้ตาราง 8 ช่องที่ตรงสเกล
    # ชนะตาราง 9 ช่องที่ผิดสเกล ส่วนในกลุ่มเดียวกันตารางที่กว้างกว่าจะชนะชิ้นส่วนบางส่วน
    out = []
    for item in sorted(found, key=lambda f: (int(misfit(f) / 0.35), -f[0].cols, misfit(f))):
        x0, y0, x1, y1 = box(item)
        if not any(x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1 for b in map(box, out)):
            out.append(item)
    return out


def _tiered_group(prices: dict[str, PriceEntry]) -> dict[int, str] | None:
    """ตรวจว่าเป็นกลุ่ม currency 3 ขั้น (ปกติ / Greater / Perfect) ที่ใช้รูปเดียวกันไหม."""
    if len(prices) < 2:
        return None
    for name in prices:
        if name.startswith(("greater ", "perfect ")):
            continue
        tiers = {1: name}
        greater = f"greater {name}"
        perfect = f"perfect {name}"
        if greater in prices:
            tiers[2] = greater
        if perfect in prices:
            tiers[3] = perfect
        if len(tiers) >= 2 and set(prices) == set(tiers.values()):
            return tiers
    return None


def detect_roman_tier(cap: Capture, x: float, y: float, w: float, h: float) -> int | None:
    """อ่านเลขโรมันขั้นไอเทม (II / III) มุมขวาล่างจากภาพความละเอียดเต็ม.
    คืน 1 (ไม่มีเลขโรมัน), 2 (II), 3 (III) หรือ None ถ้ามุมขวาล่างถูกตราจองสีทองบัง/ไม่แน่ใจ."""
    x0 = max(0, round(x + w * 0.62))
    x1 = min(cap.width, round(x + w * 0.98))
    y0 = max(0, round(y + h * 0.58))
    y1 = min(cap.height, round(y + h * 0.96))
    rw, rh = x1 - x0, y1 - y0
    if rw < 8 or rh < 10:
        return None
    px = cap.pixels
    stride = cap.width * 4

    # กันตราจองสีทองของ Ritual ที่บังมุมขวาล่าง — อย่าเดาเป็นขั้น 1
    gold = 0
    for yy in range(y0, y1):
        row = yy * stride
        for xx in range(x0, x1):
            i = row + xx * 4
            b, g, r = px[i], px[i + 1], px[i + 2]
            if r - b >= 45 and g - b >= 25 and r >= 120:
                gold += 1
    if gold >= rw * rh * 0.18:
        return None

    # หาแท่งสีขาวแนวตั้งในมุมขวาล่าง (เลขโรมัน II / III)
    min_bar_h = max(5, round(h * 0.13))
    max_bar_h = max(min_bar_h + 2, round(h * 0.36))
    max_bar_w = max(3, round(w * 0.08))
    col_runs: list[tuple[int, int, int]] = []
    for xx in range(x0, x1):
        best_len, best_top, best_bot = 0, 0, 0
        cur_len, cur_top = 0, 0
        for yy in range(y0, y1):
            i = yy * stride + xx * 4
            b, g, r = px[i], px[i + 1], px[i + 2]
            mn = b if b <= g and b <= r else (g if g <= r else r)
            mx = b if b >= g and b >= r else (g if g >= r else r)
            if mn >= 165 and mx - mn <= 45:
                if cur_len == 0:
                    cur_top = yy
                cur_len += 1
                if cur_len > best_len:
                    best_len, best_top, best_bot = cur_len, cur_top, yy
            else:
                cur_len = 0
        if min_bar_h <= best_len <= max_bar_h:
            col_runs.append((xx, best_top, best_bot))

    if not col_runs:
        return 1

    bars: list[tuple[int, int, int, int]] = []
    left = right = col_runs[0][0]
    tops, bots = [col_runs[0][1]], [col_runs[0][2]]
    for xx, top_y, bot_y in col_runs[1:]:
        if xx == right + 1:
            right = xx
            tops.append(top_y)
            bots.append(bot_y)
        else:
            bars.append((left, right, min(tops), max(bots)))
            left = right = xx
            tops, bots = [top_y], [bot_y]
    bars.append((left, right, min(tops), max(bots)))

    # กันก้อนขาวที่ไม่ใช่ขีดตัว I หรือจำนวนขีดไม่ตรง II / III
    if any((r - l + 1) > max_bar_w for l, r, _, _ in bars):
        return None
    if len(bars) not in (2, 3):
        return None
    align_tol = max(2, round(h * 0.05))
    max_gap = max(6, round(w * 0.13))
    if max(b[2] for b in bars) - min(b[2] for b in bars) > align_tol:
        return None
    if max(b[3] for b in bars) - min(b[3] for b in bars) > align_tol:
        return None
    if any(bars[k + 1][0] - bars[k][1] > max_gap for k in range(len(bars) - 1)):
        return None
    return len(bars)


def resolve_tiered_prices(cap: Capture, x: float, y: float, w: float, h: float,
                          prices: dict[str, PriceEntry]) -> dict[str, PriceEntry]:
    """เจาะจงราคาขั้นของ currency ที่ใช้รูปเดียวกัน (ปกติ / Greater / Perfect) จากเลขโรมันมุมขวาล่าง."""
    tiers = _tiered_group(prices)
    if tiers is None:
        return prices
    tier = detect_roman_tier(cap, x, y, w, h)
    if tier in tiers:
        key = tiers[tier]
        return {key: prices[key]}
    return prices


def scan_icons(cap: Capture, library: IconLibrary, index: dict[str, dict[str, PriceEntry]],
               window: tuple[int, int, int, int] | None = None) -> tuple[int, list[IconRow]]:
    """คืน (จำนวนตารางที่เจอ, ของที่จำได้). window = พื้นที่หน้าต่างเกม (left, top, w, h) —
    ขนาดช่องขึ้นกับความสูงหน้าต่าง จึงต้องรู้ถ้าเกมไม่ได้เต็มจอ. หาไม่เจอจะลองทั้งจอ."""
    from .icons import resize_capture

    full = (0, 0, cap.width, cap.height)
    areas = [full]
    if window is not None:
        left, top = max(0, window[0]), max(0, window[1])
        right = min(cap.width, window[0] + window[2])
        bottom = min(cap.height, window[1] + window[3])
        # หน้าต่างล้นออกนอกจอ: ความสูงจริงยังต้องใช้ window[3] คำนวณขนาดช่อง
        if right - left >= 400 and bottom - top >= 300:
            areas.insert(0, (left, top, right - left, bottom - top))
    for area in dict.fromkeys(areas):
        left, top, width, height = area
        game_height = window[3] if window is not None and area != full else height
        source = cap if area == full else crop(cap, *area)
        found = []  # (ตาราง, ภาพที่ย่อแล้ว, อัตราย่อ)
        for factor in CELL_SCALES:
            scale = CELL / (CELL_PER_HEIGHT * game_height * factor)
            small = resize_capture(source, scale)
            found += [(g, small, scale) for g in find_grids(small.pixels, small.width, small.height)]
        if not found:
            continue
        rows = []
        grids = pick_grids(found)
        for grid, small, scale in grids:
            for hit in match_grid(small.pixels, small.width, small.height, grid, library):
                prices = {name: entry for key in hit.icons for name, entry in index.get(key, {}).items()}
                if prices:
                    hx, hy, hw, hh = hit.x / scale, hit.y / scale, hit.w / scale, hit.h / scale
                    prices = resolve_tiered_prices(source, hx, hy, hw, hh, prices)
                    rows.append(IconRow(left + hx, top + hy, hw, hh,
                                        tuple(prices), tuple(prices.values()), hit.score))
        return len(grids), rows
    return 0, []
