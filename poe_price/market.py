"""Portable PoE2 price browser. No screenshot, global hooks or clipboard polling."""

from __future__ import annotations

import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .client import PriceFetchError, fetch_league_index
from .clip_price import entry_value, fmt_price, quote_item
from .item_text import parse_item_text
from .leagues import DEFAULT_LEAGUE
from .normalizer import normalize
from .repository import PriceRepository

UNITS = ("divine", "exalted", "chaos")
BG, PANEL, EDGE = "#10151c", "#18212b", "#314253"
INK, MUTED, GOLD, TEAL = "#eff3f5", "#aabaca", "#f3c575", "#89ddc1"
FONT = {"win32": "Leelawadee UI", "darwin": "Thonburi"}.get(sys.platform, "Noto Sans Thai")
IMAGES = Path(__file__).resolve().parent.parent / "img"


def search(snapshot, query, order="", descending=False):
    """Match all words locally. Put the exact name first unless sorting explicitly."""
    key = normalize(query)
    words = key.split()
    rows = [(name, entry) for name, entry in snapshot.prices.items()
            if all(word in name for word in words)]
    if order in UNITS:
        rows.sort(key=lambda pair: entry_value(pair[1], order), reverse=descending)
        rows.sort(key=lambda pair: not pair[1].has_market_data)
    elif order == "name":
        rows.sort(key=lambda pair: pair[0], reverse=descending)
    else:
        rows.sort(key=lambda pair: (pair[0] != key, not pair[0].startswith(key),
                                    not pair[1].has_market_data))
    return rows


def totals(entry, quantity):
    if not entry or not entry.has_market_data:
        return ("—",) * 3
    return tuple(fmt_price(value * quantity) if value > 0 else "—"
                 for value in (entry_value(entry, unit) for unit in UNITS))


class Market:
    def __init__(self, root):
        self.root = root
        self.repo = PriceRepository()
        self.results = queue.SimpleQueue()
        self.item = None
        self.order, self.descending = "", False
        self.query = tk.StringVar(root)
        self.quantity = tk.StringVar(root, "1")
        self.league = tk.StringVar(root, DEFAULT_LEAGUE)
        self.status = tk.StringVar(root)
        self.summary = tk.StringVar(root)
        self.loading = False
        self.refresh_job = None
        self.filter_job = None
        root.title("PoE Price Check  /  ตลาด PoE 2")
        root.configure(bg=BG, padx=24, pady=18)
        root.minsize(740, 450)
        root.geometry("950x636")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(3, weight=1)
        self._style()
        self._header()
        self._filters()
        self._table()
        tk.Label(root, textvariable=self.status, bg=BG, fg=TEAL, font=(FONT, 10),
                 anchor="w").grid(row=4, column=0, sticky="ew", pady=(12, 0))
        self.query.trace_add("write", self._typed)
        self.quantity.trace_add("write", self._schedule_render)
        root.bind("<Escape>", self.clear)
        root.bind("<Control-f>", self.focus)
        if sys.platform == "darwin":
            root.bind("<Command-f>", self.focus)
        root.bind("<F5>", self.refresh)
        self.focus()
        self.refresh()

    def _style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=(FONT, 11), background=PANEL, foreground=INK,
                        bordercolor=EDGE, lightcolor=EDGE, darkcolor=EDGE, arrowcolor=INK)
        style.configure("TButton", padding=(12, 6), background=EDGE)
        style.map("TButton", background=[("active", "#40596f")])
        style.configure("Gold.TButton", foreground=BG, background=GOLD, font=(FONT, 11, "bold"))
        style.map("Gold.TButton", background=[("disabled", MUTED), ("active", "#ffda99")])
        for name in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(name, fieldbackground=PANEL, padding=7, insertcolor=INK)
            style.map(name, fieldbackground=[("readonly", PANEL)], foreground=[("readonly", INK)],
                      bordercolor=[("focus", GOLD)])
        style.configure("Vertical.TScrollbar", troughcolor=BG, background=EDGE)
        style.configure("Treeview", rowheight=36, background=PANEL, fieldbackground=PANEL,
                        borderwidth=0, font=(FONT, 11))
        style.map("Treeview", background=[("selected", "#344b55")], foreground=[("selected", INK)])
        style.configure("Treeview.Heading", foreground=GOLD, background="#263340",
                        font=(FONT, 11, "bold"), padding=(8, 8))
        style.map("Treeview.Heading", background=[("active", "#35485b")])
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 11))

    def _header(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.grid(row=0, sticky="ew", pady=(0, 16))
        bar.columnconfigure(1, weight=1)
        self.logo = tk.PhotoImage(file=str(IMAGES / "divine.png"))
        tk.Label(bar, image=self.logo, bg=BG).grid(row=0, column=0)
        tk.Label(bar, text="PoE 2  /  ราคาตลาด", font=(FONT, 18, "bold"), bg=BG, fg=INK).grid(
            row=0, column=1, sticky="w", padx=10)
        tk.Label(bar, text="ลีก", font=(FONT, 11), bg=BG, fg=MUTED).grid(row=0, column=2)
        self.selector = ttk.Combobox(bar, textvariable=self.league, font=(FONT, 11), state="readonly",
                                     values=[DEFAULT_LEAGUE, "Standard", "Hardcore"], width=26)
        self.selector.grid(row=0, column=3, padx=10)
        self.selector.bind("<<ComboboxSelected>>", self.refresh)
        self.button = ttk.Button(bar, text="อัปเดตราคา", style="Gold.TButton", command=self.refresh)
        self.button.grid(row=0, column=4)

    def _filters(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.grid(row=1, sticky="ew")
        bar.columnconfigure(0, weight=1)
        for col, label in ((0, "ค้นหาชื่อไอเทมภาษาอังกฤษ"), (3, "จำนวนชิ้น")):
            tk.Label(bar, text=label, bg=BG, fg=MUTED, font=(FONT, 10)).grid(
                row=0, column=col, sticky="w", pady=(0, 4))
        self.field = ttk.Entry(bar, textvariable=self.query, font=(FONT, 12))
        self.field.grid(row=1, column=0, sticky="ew")
        self.field.bind("<<Paste>>", self.paste)
        ttk.Button(bar, text="วางไอเทม", command=self.paste).grid(row=1, column=1, padx=8)
        ttk.Button(bar, text="ล้าง", command=self.clear, width=6).grid(row=1, column=2, padx=(0, 18))
        ttk.Spinbox(bar, from_=1, to=999999, textvariable=self.quantity, font=(FONT, 12),
                    width=8, justify="right").grid(row=1, column=3)
        tk.Label(self.root, textvariable=self.summary, font=(FONT, 10), bg=BG, fg=MUTED,
                 anchor="w").grid(row=2, sticky="ew", pady=(14, 6))

    def _table(self):
        frame = tk.Frame(self.root, bg=PANEL)
        frame.grid(row=3, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(frame, columns=("name", *UNITS), show="headings", selectmode="browse")
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.table.tag_configure("alternate", background="#1d2834")
        self.table.tag_configure("missing", foreground=MUTED)
        for col in ("name", *UNITS):
            align = "w" if col == "name" else "e"
            self.table.column(col, anchor=align, width=330 if col == "name" else 155, minwidth=110)
            self.table.heading(col, text="ไอเทม" if col == "name" else col.title(), anchor=align,
                               command=lambda key=col: self.sort(key))

    def sort(self, key):
        self.descending = not self.descending if key == self.order else key != "name"
        self.order = key
        for col in ("name", *UNITS):
            arrow = (" ↓" if self.descending else " ↑") if col == key else ""
            self.table.heading(col, text=("ไอเทม" if col == "name" else col.title()) + arrow)
        self.render()

    def focus(self, event=None):
        self.field.focus_set()
        self.field.selection_range(0, "end")
        return "break"

    def clear(self, event=None):
        self.query.set("")
        self.quantity.set("1")
        self.focus()

    def paste(self, event=None):
        try:
            text = self.root.clipboard_get().strip()
            if not text or len(text) > 65536:
                raise ValueError
            item = parse_item_text(text)
            if item is None and ("\n" in text or len(text) > 150):
                raise ValueError
            if item and item.stack > 999999:
                raise ValueError
            self.query.set(item.name if item else text)
            self.item = item
            self.quantity.set(str(item.stack if item else 1))
        except (tk.TclError, ValueError):
            self.summary.set("วางชื่อหนึ่งรายการหรือข้อความไอเทมภาษาอังกฤษจากเกม")
        return "break"

    def _typed(self, *_):
        self.item = None
        self._schedule_render()

    def _schedule_render(self, *_):
        if self.filter_job:
            self.root.after_cancel(self.filter_job)
        self.filter_job = self.root.after(100, self.render)

    def render(self):
        if self.filter_job:
            self.root.after_cancel(self.filter_job)
            self.filter_job = None
        self.table.delete(*self.table.get_children())
        amount = self.quantity.get()
        if not amount.isascii() or not amount.isdigit() or len(amount) > 6 or int(amount) < 1:
            self.summary.set("กรอกจำนวน 1 ถึง 999,999 ชิ้น")
            return
        snap = self.repo.snapshot
        if not snap.item_count:
            self.summary.set("กำลังดึงข้อมูล…" if self.loading else "ไม่มีข้อมูล ลองเลือกลีกอื่นหรืออัปเดตอีกครั้ง")
            return
        if self.item:
            quote = quote_item(snap, self.item)
            if quote.note:
                self.summary.set(quote.note)
                return
            rows = [(self.item.name, quote.entry)]
        else:
            rows = search(snap, self.query.get(), self.order, self.descending)
        for i, (name, entry) in enumerate(rows):
            label = name if self.item else entry.display_name or name.title()
            tag = "missing" if not entry.has_market_data else ("alternate" if i % 2 else "normal")
            self.table.insert("", "end", values=("  " + label, *totals(entry, int(amount))), tags=(tag,))
        self.table.yview_moveto(0)
        self.summary.set(f"{len(rows):,} รายการ   ·   ราคารวม {int(amount):,} ชิ้น   ·   — ไม่มีข้อมูลราคา"
                         if rows else "ไม่พบไอเทม ลองพิมพ์ชื่อให้สั้นลงหรือเปลี่ยนลีก")

    def refresh(self, event=None):
        if self.loading:
            return
        if self.refresh_job:
            self.root.after_cancel(self.refresh_job)
            self.refresh_job = None
        self.loading = True
        self.selector.configure(state="disabled")
        self.button.configure(state="disabled")
        self.status.set("กำลังอัปเดตจาก poe.ninja…")
        self.repo.league = self.league.get()
        self.render()
        threading.Thread(target=self._fetch, daemon=True).start()
        self.root.after(80, self._poll)

    def _fetch(self):
        names = []
        try:
            index = fetch_league_index()
            names = index.names
            next_league = index.successor(self.repo.league) or self.repo.league
        except PriceFetchError:
            next_league = self.repo.league
        if next_league != self.repo.league:
            self.results.put((names, next_league))
            return
        try:
            self.repo.fetch()
        finally:
            self.results.put((names, None))

    def _poll(self):
        try:
            names, successor = self.results.get_nowait()
        except queue.Empty:
            self.root.after(80, self._poll)
            return
        self.loading = False
        if successor:
            self.league.set(successor)
            self.refresh()
            return
        self.league.set(self.repo.league)
        if names:
            self.selector.configure(values=names)
        self.selector.configure(state="readonly")
        self.button.configure(state="normal")
        snap = self.repo.snapshot
        stamp = time.strftime("%H:%M", time.localtime(snap.fetched_at)) if snap.fetched_at else ""
        text = f"poe.ninja   ·   อัปเดต {stamp} น." if snap.item_count else "โหลดราคาไม่ได้ ตรวจสอบอินเทอร์เน็ต"
        if snap.failed and snap.item_count:
            text += f"   ·   {len(snap.failed)} หมวดอาจเป็นราคาเก่าหรือไม่มีข้อมูล"
        self.status.set(text + "   ·   อัปเดตอัตโนมัติทุก 10 นาที")
        self.render()
        self.refresh_job = self.root.after(600_000, self.refresh)


def main() -> int:
    root = tk.Tk()
    Market(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
