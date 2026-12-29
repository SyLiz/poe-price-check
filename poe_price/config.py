"""ตั้งค่าโปรแกรม (league, พื้นที่จับภาพ ฯลฯ) — เก็บเป็น JSON ด้วย stdlib ล้วน.

เก็บไว้ที่ %LOCALAPPDATA%\\PoePriceCheckSyLiz\\config.json (ถ้าไม่มีก็ใช้โฮมไดเรกทอรี)
เพื่อให้ค่า calibration อยู่รอดข้ามการอัปเดตเวอร์ชัน.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass

from .leagues import DEFAULT_LEAGUE

APP_NAME = "PoePriceCheckSyLiz"
AUTO_HIDE_CHOICES = (0, 10, 20, 30, 60)  # วินาที; 0 = ไม่หายเอง
REFRESH_CHOICES = (5, 6, 7, 8, 9, 10)    # นาที; ถี่กว่านี้เกรงใจ poe.ninja


def data_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def config_path() -> str:
    return os.path.join(data_dir(), "config.json")


@dataclass
class AppConfig:
    league: str = DEFAULT_LEAGUE  # ลีกจบเมื่อไหร่ app ย้ายให้เองตอนเปิด (ดู leagues.py)
    # พื้นที่จับภาพ (left, top, width, height); None = ยังไม่ได้ calibrate
    region: tuple[int, int, int, int] | None = None
    scan_interval: float = 1.0          # วินาทีต่อรอบสแกน
    currency: str = "divine"            # หน่วยที่จะแสดง: "divine" | "exalted" | "chaos"
    show_unmatched: bool = False        # โชว์บรรทัดที่จับคู่ไม่ได้ด้วยไหม
    window_alpha: int = 190             # ความโปร่งแสงของ overlay (0-255; มาก=ทึบ)
    # ปุ่มลัด (ชื่อปุ่ม เช่น "F2") — ตั้งได้ผ่านหน้า Settings.
    # default เลี่ยง F5 (มักชนปุ่มในเกม) ใช้ F2/F6
    toggle_key: str = "F2"
    currency_key: str = "F6"
    icon_key: str = "F3"                # จำรูปไอคอนในตาราง (Ritual / ทรัพย์จากสงคราม / กระเป๋า / stash)
    settings_key: str = "F8"            # เปิดหน้าตั้งค่า (F8 ชนปุ่มถ่ายภาพหน้าจอของเกม -> ให้เปลี่ยนได้)
    hide_overlay_key: str = "F9"        # ซ่อน/แสดง overlay ทั้งหมด (ป้ายราคา + ปุ่มลอย)
    auto_hide: int = 30                 # ราคาจาก F2/F3 หายเองกี่วินาที (0 = ค้างจนกดปุ่มซ้ำ)
    thai_ocr: bool = True
    floating_button: bool = True
    button_position: tuple[int, int] | None = None
    hide_on_wasd: bool = True           # ซ่อนเมื่อกดปุ่มเดินในเกม
    refresh_minutes: int = 10           # ดึงราคาใหม่ทุกกี่นาที (5-10)
    # โหมด Ctrl+C: ผู้เล่นกด Ctrl+C บนไอเทมเอง -> ขึ้นราคาข้างเมาส์ (อ่าน clipboard อย่างเดียว)
    clipboard_mode: bool = False
    # ถามราคาเทรดจริงจาก pathofexile.com (ยูนีค, โหมด Ctrl+C) — ต่อเน็ตเพิ่มอีกที่ จึงปิดไว้ก่อน
    trade_enabled: bool = False

    def save(self, path: str | None = None) -> None:
        path = path or config_path()
        data = asdict(self)
        # Before v0.3.5, an untouched checkbox also saved thai_ocr=false.
        # Only an explicit English-only selection in the new UI opts out.
        data["ocr_mode"] = "auto" if data.pop("thai_ocr") else "english"
        if self.region is not None:
            data["region"] = list(self.region)
        # เขียนไฟล์ชั่วคราวให้เสร็จก่อนค่อยสลับ — ถูกฆ่ากลางทาง ไฟล์เดิมต้องไม่ขาดครึ่ง
        temp = path + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temp, path)

    @classmethod
    def load(cls, path: str | None = None) -> "AppConfig":
        """อ่าน config. ไฟล์เสีย -> ค่าเริ่มต้นทั้งหมด; ค่าไหนเพี้ยน -> ค่าเริ่มต้นเฉพาะค่านั้น."""
        path = path or config_path()
        if not os.path.exists(path):
            return cls()
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):  # ValueError = JSON เสีย หรือไม่ใช่ utf-8
            return cls()
        if not isinstance(data, dict):
            return cls()
        default = cls()
        # Keep the previous opt-out when upgrading from mouse dismissal.
        if "hide_on_wasd" not in data and data.get("hide_on_click") is False:
            data["hide_on_wasd"] = False

        def text(name: str) -> str:
            value = data.get(name)
            return value if isinstance(value, str) and value.strip() else getattr(default, name)

        def number(name: str, kind=int):
            try:
                return kind(data[name])
            except (KeyError, TypeError, ValueError, OverflowError):
                return getattr(default, name)

        def flag(name: str) -> bool:
            value = data.get(name)
            return value if isinstance(value, bool) else getattr(default, name)

        region = data.get("region")
        if not (isinstance(region, list) and len(region) == 4 and all(isinstance(n, int) for n in region)):
            region = None
        position = data.get("button_position")
        if not (isinstance(position, list) and len(position) == 2
                and all(type(n) is int and abs(n) < 1_000_000 for n in position)):
            position = None
        currency = text("currency")
        cfg = cls(
            league=text("league"),
            region=tuple(region) if region else None,
            scan_interval=number("scan_interval", float),
            currency=currency if currency in ("divine", "exalted", "chaos") else default.currency,
            show_unmatched=flag("show_unmatched"),
            window_alpha=min(255, max(60, number("window_alpha"))),
            toggle_key=text("toggle_key"),
            currency_key=text("currency_key"),
            icon_key=text("icon_key"),
            settings_key=text("settings_key"),
            hide_overlay_key=text("hide_overlay_key"),
            auto_hide=max(0, number("auto_hide")),
            thai_ocr=data.get("ocr_mode") != "english",
            floating_button=flag("floating_button"),
            button_position=tuple(position) if position else None,
            hide_on_wasd=flag("hide_on_wasd"),
            refresh_minutes=min(max(number("refresh_minutes"), REFRESH_CHOICES[0]), REFRESH_CHOICES[-1]),
            clipboard_mode=flag("clipboard_mode"),
            trade_enabled=flag("trade_enabled"),
        )
        # ผู้ใช้เดิมอาจตั้ง F3 เป็นปุ่มอื่นไว้ก่อนมีโหมดจำรูป -> ย้ายปุ่มจำรูปไปปุ่มที่ว่าง
        used = (cfg.toggle_key, cfg.currency_key, cfg.settings_key)
        if cfg.icon_key in used:
            cfg.icon_key = next(k for k in ("F3", "F10", "F11", "F12") if k not in used)
        # ผู้ใช้เดิมอาจตั้ง F9 เป็นปุ่มอื่นไว้ก่อนมีโหมดซ่อน overlay -> ย้ายไปปุ่มที่ว่าง
        used_all = (cfg.toggle_key, cfg.icon_key, cfg.currency_key, cfg.settings_key)
        if cfg.hide_overlay_key in used_all:
            cfg.hide_overlay_key = next(
                k for k in ("F9", "F10", "F11", "F12", "Insert", "End") if k not in used_all
            )
        return cfg
