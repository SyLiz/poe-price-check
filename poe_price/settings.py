"""หน้าต่างตั้งค่า (Settings) + หน้าวิธีใช้งาน (Help).

เป็นหน้าต่าง Tk ปกติ (มีกรอบ คลิกได้) แยกจาก overlay ที่คลิกทะลุ. เปิดด้วยปุ่ม F8
(เปลี่ยนได้) หรือเปิดโปรแกรมซ้ำ.
ใช้ฟอนต์ Leelawadee UI (ไทยคมชัด) + ตัวหนา ให้อ่านง่าย.
"""

from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import font as tkfont
from tkinter import ttk

from .config import AUTO_HIDE_CHOICES, REFRESH_CHOICES, AppConfig
from .hotkeys import KEY_ORDER
from .leagues import DEFAULT_LEAGUE

_CURRENCIES = ["divine", "exalted", "chaos"]
# fallback เมื่อยังดึงรายชื่อลีกจาก poe.ninja ไม่ได้ (เพิ่งเปิด/เน็ตพัง) —
# ปกติรายการจริงมาจาก client.fetch_league_index() ผ่านพารามิเตอร์ leagues ของ open_settings
_LEAGUE_SUGGESTIONS = [DEFAULT_LEAGUE, f"HC {DEFAULT_LEAGUE}", "Standard", "Hardcore"]

# ลิงก์สนับสนุน (YouTube membership) — เปิดในเบราว์เซอร์ ไม่ล็อกฟีเจอร์ใด ๆ
SUPPORT_URL = "https://www.youtube.com/c/NokrangerChannel/join"

# ฟอนต์ที่ไทยคมชัด (มีในทุก Windows; ถ้าไม่มี Tk จะ fallback ให้เอง)
_FONT = "Leelawadee UI"
_FG = "#1a1a1a"          # สีตัวอักษรเข้ม อ่านชัด


def _hide_label(seconds: int) -> str:
    return f"{seconds} วินาที" if seconds else "ปิดตัวจับเวลา"


def _fonts():
    return {
        "base": tkfont.Font(family=_FONT, size=12),
        "label": tkfont.Font(family=_FONT, size=12, weight="bold"),
        "btn": tkfont.Font(family=_FONT, size=13, weight="bold"),
        "head": tkfont.Font(family=_FONT, size=15, weight="bold"),
    }


def open_help(parent: tk.Misc, config: AppConfig) -> tk.Toplevel:
    """หน้าต่าง 'วิธีใช้งาน' — อธิบายการใช้งานเป็นภาษาไทยชัด ๆ."""
    win = tk.Toplevel(parent)
    win.title("วิธีใช้งาน — PoE Price Check")
    win.attributes("-topmost", True)
    win.resizable(True, True)
    f = _fonts()

    txt = tk.Text(win, width=50, height=28, wrap="word", font=f["base"],
                  bg="#ffffff", fg=_FG, padx=20, pady=16, relief="flat",
                  cursor="arrow", spacing2=2)
    txt.tag_configure("h", font=f["head"], foreground="#10508c", spacing1=12, spacing3=6)
    txt.tag_configure("b", font=f["label"])

    def add(text: str, tag: str | None = None):
        txt.insert("end", text + "\n", tag) if tag else txt.insert("end", text + "\n")

    add("วิธีใช้งาน 4 ขั้นตอน", "h")
    add("1. ตั้งเกมเป็นโหมด Windowed หรือ Borderless")
    add("    (ห้าม Fullscreen เด็ดขาด — ไม่งั้นจอดำ ราคาไม่ขึ้น)")
    add("2. เปิดโปรแกรม รอมุมซ้ายบนขึ้น “พร้อม! ได้ราคา…”")
    add("3. ในเกม เปิดหน้าต่างของ / ค่าเงิน / รางวัล")
    add(f"4. กด {config.toggle_key} เพื่ออ่านราคา กดซ้ำเพื่อล้างป้ายเดิมและสแกนใหม่")

    add("ปุ่มลัด", "h")
    add(f"{config.toggle_key}     อ่านชื่อและแสดงราคา")
    add(f"{config.icon_key}     จำรูปของในช่อง (Ritual / ทรัพย์จากสงคราม / กระเป๋า / stash)")
    add(f"{config.currency_key}     สลับหน่วยเงิน (divine / exalted / chaos)")
    add(f"{config.settings_key}     เปิดหน้าตั้งค่า (หรือเปิดไฟล์ Settings ในโฟลเดอร์โปรแกรม)")
    add(f"{config.hide_overlay_key}     ซ่อน/แสดง overlay ทั้งหมด (ป้ายราคา + ปุ่มลอย)")
    add("Ctrl + Alt + Q     ปิดโปรแกรม")

    add("ภาษาเกม", "h")
    add("•  อ่านชื่อไทยและอังกฤษบนแผงแลกของอัตโนมัติ ใช้ปุ่มอ่านชื่อหรือคลิกปุ่มลอยได้เลย")
    add("•  ครั้งแรกโหลดโมเดลจาก Hugging Face และรายชื่อจาก GitHub แล้วเก็บไว้ในเครื่อง")
    add("•  ข้ามแถวที่อ่านไม่ชัดหรือไม่มีชื่อในตาราง เกมภาษาอังกฤษใช้ Windows OCR ได้ตามเดิม")
    add("เคล็ดลับ", "h")
    add(f"•  เลื่อนหน้า/เปลี่ยนของ แล้วกด {config.toggle_key} ใหม่ เพื่ออ่านอีกรอบ")
    add("•  6 (2 each) คือราคารวมประมาณ 6 จาก 3 ชิ้น ชิ้นละ 2 สีเขียวคือยอดรวมสูงสุด")
    add("•  ปุ่มลอย Divine Orb คลิกซ้ายอ่านชื่อ คลิกขวาจำรูป ลากเพื่อย้ายตำแหน่ง")
    add("•  กด W, A, S หรือ D ในเกมเพื่อซ่อนราคา เปิดหรือปิดได้ในแท็บราคาและหน้าจอ")
    add("•  คลิกไอคอน Divine Orb ข้างนาฬิกาเพื่อตั้งค่า คลิกขวาเพื่อเปิดเมนู")
    add("•  ถ้าปุ่มชนกับเกม เปลี่ยนได้ในแท็บปุ่มลัด")
    add("•  ลีกจบเมื่อไหร่ โปรแกรมเปลี่ยนเป็นลีกใหม่ให้เอง (HC ไป HC)")
    add("•  อยากเลือกเองก็ได้ ในช่อง League")
    add("•  ราคาอัปเดตเองทุก 5-10 นาที (ตั้งได้ในหน้าตั้งค่า) — อยากได้สดกด “ดึงราคาใหม่ตอนนี้”")
    add("•  ราคายูนีค = ราคาเฉลี่ยบน poe.ninja (ไม่ดู roll / corrupt ของชิ้นจริง)")

    add(f"โหมดจำรูป {config.icon_key} (หน้าต่างที่ไม่มีชื่อ)", "h")
    add(f"•  เปิดหน้าต่าง Ritual / ทรัพย์จากสงคราม / กระเป๋า / stash เลื่อนเมาส์ออกจากไอเทม แล้วกด {config.icon_key}")
    add("•  แสดงราคาต่อชิ้นในแต่ละช่อง กดอีกครั้งเพื่อล้างผลเก่าและสแกนใหม่")
    add(f"•  ไอคอนหน้าตัวเลข = หน่วยเงิน กด {config.currency_key} เปลี่ยนได้ทันที")
    add("•  ลงท้าย + = รูปนี้มีหลายแบบ ราคาอย่างน้อยเท่านี้ — กด Ctrl+C ดูตัวจริง")
    add("•  ช่องที่ไม่มีราคา = จำไม่ได้ / rare / magic")
    add("•  ครั้งแรกต้องโหลดรูปไอคอนก่อน (~12 MB ครั้งเดียว)")

    add("โหมด Ctrl+C (เปิดในแท็บความเป็นส่วนตัว)", "h")
    add("•  เอาเมาส์ชี้ไอเทมในเกม แล้วกด Ctrl+C — ราคาขึ้นข้างเมาส์ (หายเองใน 15 วินาที)")
    add("•  รู้ชื่อ + ฐานเป๊ะ ยูนีคได้ราคาของฐานนั้นจริง (เช่น Runemastered)")
    add("•  เปิด “ถามราคาเทรดจริง” = ยูนีคจะได้ราคาจากเว็บเทรด GGG ด้วย")
    add("   (ค่ากลางของ 10 ชิ้นที่ซื้อได้ทันทีถูกสุด · ไม่ใช้บัญชีของคุณ)")

    add("ราคาไม่ขึ้น? เช็คนี่", "h")
    add("•  เกมต้องเป็น Windowed / Borderless")
    add("•  ถ้าขึ้น “ดึงราคาไม่ได้” → กด “ดึงราคาใหม่ตอนนี้”")
    add("•  ยูนีคที่ยังไม่ identify (เห็นแค่ชื่อฐาน) ตีราคาไม่ได้")
    add("•  ของบางชนิด (เจมตัด / Precursor Tablet) ยังไม่รองรับ")

    txt.configure(state="disabled")
    scroll = ttk.Scrollbar(win, command=txt.yview)
    txt.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    txt.pack(fill="both", expand=True)

    style = ttk.Style(win)
    style.configure("Help.TButton", font=f["btn"], padding=(24, 10))
    ttk.Button(win, text="ปิด (Close)", style="Help.TButton",
               command=win.destroy).pack(pady=(0, 16))

    win.transient(parent)
    win.bind("<Escape>", lambda _e: win.destroy())
    win.grab_set()
    win.focus_force()
    win.update_idletasks()
    return win


def open_settings(parent: tk.Misc, config: AppConfig, on_save, on_refresh=None, on_quit=None,
                  leagues: list[str] | None = None) -> tk.Toplevel:
    win = tk.Toplevel(parent)
    win.title("PoE Price Check  /  ตั้งค่า Overlay")
    win.attributes("-topmost", True)
    win.resizable(False, False)
    f = _fonts()
    style = ttk.Style(win)
    style.theme_use("clam")
    style.configure(".", font=f["base"], background="#f3f5f7", foreground=_FG)
    style.configure("TNotebook.Tab", padding=(16, 8), font=f["label"])
    style.map("TNotebook.Tab", background=[("selected", "#233446")], foreground=[("selected", "white")])
    style.configure("TButton", padding=(12, 6))
    style.configure("Save.TButton", background="#155b50", foreground="white", font=f["label"])
    style.map("Save.TButton", background=[("active", "#217566")])
    win.option_add("*TCombobox*Listbox.font", f["base"])

    body = ttk.Frame(win, padding=18)
    body.pack(fill="both")
    head = ttk.Frame(body)
    head.pack(fill="x", pady=(0, 12))
    ttk.Label(head, text="ตั้งค่า Overlay", font=f["head"]).pack(side="left")
    ttk.Button(head, text="วิธีใช้งาน", command=lambda: open_help(win, config)).pack(side="right")
    tabs = ttk.Notebook(body)
    tabs.pack(fill="both")
    general, keys, privacy = [ttk.Frame(tabs, padding=(16, 12)) for _ in range(3)]
    for page, title in ((general, "ราคาและหน้าจอ"), (keys, "ปุ่มลัด"), (privacy, "ความเป็นส่วนตัว")):
        tabs.add(page, text=title)
        page.columnconfigure(1, weight=1)

    def combo(page, row, label, value, choices, editable=False):
        var = tk.StringVar(win, value)
        ttk.Label(page, text=label).grid(row=row, column=0, sticky="w", padx=(0, 28))
        ttk.Combobox(page, textvariable=var, font=f["base"], values=choices, width=27,
                     state="normal" if editable else "readonly").grid(
            row=row, column=1, sticky="ew", pady=6)
        return var

    names = list(dict.fromkeys([config.league, *(leagues or _LEAGUE_SUGGESTIONS)]))
    league = combo(general, 0, "ลีก", config.league, names, True)
    currency = combo(general, 1, "หน่วยเงิน", config.currency, _CURRENCIES)
    refresh = combo(general, 2, "อัปเดตทุก (นาที)", config.refresh_minutes, REFRESH_CHOICES)
    times = {_hide_label(n): n for n in sorted({*AUTO_HIDE_CHOICES, config.auto_hide})}
    hide = combo(general, 3, "ซ่อนราคาเมื่อครบ", _hide_label(config.auto_hide), list(times))
    alpha = tk.DoubleVar(win, config.window_alpha)
    ttk.Label(general, text="ความทึบของป้าย").grid(row=4, column=0, sticky="w", pady=8)
    ttk.Scale(general, from_=60, to=255, variable=alpha).grid(row=4, column=1, sticky="ew")
    movement = tk.BooleanVar(win, config.hide_on_wasd)
    ttk.Checkbutton(general, text="ซ่อนราคาเมื่อกด W, A, S หรือ D ในเกม", variable=movement).grid(
        row=5, column=0, columnspan=2, sticky="w", pady=6)
    floating = tk.BooleanVar(win, config.floating_button)
    ttk.Checkbutton(general, text="แสดงปุ่มลอย  ·  คลิกซ้ายอ่านชื่อ  คลิกขวาจำรูป",
                    variable=floating).grid(row=6, column=0, columnspan=2, sticky="w", pady=4)
    languages = ("ไทย + อังกฤษ (อัตโนมัติ)", "อังกฤษเท่านั้น")
    language = combo(general, 7, "ภาษาเกม", languages[0] if config.thai_ocr else languages[1], languages)
    ttk.Label(general, text="โหมดอัตโนมัติโหลดข้อมูลครั้งแรกประมาณ 4 MB · อ่านภาพในเครื่อง",
              foreground="#495c70").grid(row=8, columnspan=2, sticky="w", padx=18)
    msg = ttk.Label(body, foreground="#a52719")

    if on_refresh:
        def refresh_now():
            if league.get().strip() != config.league:
                msg.configure(text="กดบันทึกเพื่อเปลี่ยนลีกและอัปเดตราคา")
                return
            on_refresh()
            msg.configure(text="ดูสถานะการอัปเดตที่มุมซ้ายบนของจอ", foreground="#155b50")
        ttk.Button(general, text="ดึงราคาใหม่ตอนนี้", command=refresh_now).grid(
            row=9, column=1, sticky="ew", pady=(8, 0))

    shortcuts = {}
    for i, (field, label) in enumerate((("toggle_key", "อ่านชื่อและแสดงราคา"),
                                        ("icon_key", "จำรูปในกระเป๋า"),
                                        ("currency_key", "สลับหน่วยเงิน"),
                                        ("hide_overlay_key", "ซ่อน/แสดง overlay"),
                                        ("settings_key", "เปิดหน้าตั้งค่า"))):
        shortcuts[field] = combo(keys, i, label, getattr(config, field), KEY_ORDER)
    ttk.Label(keys, text="เลือกปุ่มที่ไม่ซ้ำกับเกม   ·   Ctrl+Alt+Q ปิดโปรแกรม",
              foreground="#495c70").grid(row=5, columnspan=2, sticky="w", pady=12)

    clip = tk.BooleanVar(win, config.clipboard_mode)
    trade = tk.BooleanVar(win, config.trade_enabled and config.clipboard_mode)

    def update_trade():
        if not clip.get():
            trade.set(False)
        trade_box.configure(state="normal" if clip.get() else "disabled")

    ttk.Checkbutton(privacy, text="อ่านคลิปบอร์ดเมื่อกด Ctrl+C ในเกม", variable=clip,
                    command=update_trade).grid(row=0, sticky="w", pady=(8, 0))
    trade_box = ttk.Checkbutton(privacy, text="ถามราคาเทรดจริงจาก pathofexile.com", variable=trade)
    trade_box.grid(row=1, sticky="w", pady=(14, 0))
    update_trade()
    ttk.Label(privacy, text="เมื่อเปิดเทรด จะส่งลีก ชื่อ ฐาน และสถานะ Corrupted\n"
              "ของไอเทม Unique ไปยังเว็บเทรดของ GGG", foreground="#495c70").grid(
        row=2, sticky="w", padx=18, pady=4)
    ttk.Separator(privacy).grid(row=3, sticky="ew", pady=12)
    ttk.Label(privacy, text="การอ่านภาพใช้เฉพาะพื้นที่เกมบนจอหลัก\n"
              "ประมวลผลในเครื่องและไม่บันทึกข้อความ OCR").grid(row=4, sticky="w")

    def save():
        chosen = {key: var.get() for key, var in shortcuts.items()}
        if len(set(chosen.values())) != len(chosen):
            tabs.select(keys)
            msg.configure(text="ปุ่มลัดซ้ำกัน กรุณาเลือกปุ่มอื่น", foreground="#a52719")
            return
        result = dict(chosen, league=league.get().strip() or config.league,
                      currency=currency.get(), window_alpha=round(alpha.get()),
                      auto_hide=times[hide.get()], hide_on_wasd=movement.get(),
                      thai_ocr=language.get() == languages[0], floating_button=floating.get(),
                      refresh_minutes=int(refresh.get()),
                      clipboard_mode=clip.get(), trade_enabled=clip.get() and trade.get())
        win.destroy()
        on_save(result)

    msg.pack(anchor="w", pady=4)
    actions = ttk.Frame(body)
    actions.pack(fill="x")
    if on_quit:
        ttk.Button(actions, text="ปิดโปรแกรม", command=on_quit).pack(side="left")
    ttk.Button(actions, text="บันทึก", style="Save.TButton", command=save).pack(side="right")
    ttk.Button(actions, text="ยกเลิก", command=win.destroy).pack(side="right", padx=8)
    support = ttk.Label(body, text="สนับสนุนผู้พัฒนาต้นฉบับบน YouTube",
                        foreground="#495c70", cursor="hand2", font=(_FONT, 10))
    support.pack(pady=(12, 0))
    support.bind("<Button-1>", lambda _e: webbrowser.open(SUPPORT_URL))
    win.bind("<Escape>", lambda _e: win.destroy())
    win.grab_set()
    win.focus_force()
    win.update_idletasks()
    return win
