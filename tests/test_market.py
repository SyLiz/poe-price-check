"""Portable search and UI regression tests. No network or system clipboard access."""

import time
import tkinter as tk
import unittest
from unittest.mock import patch

from poe_price import market
from poe_price.leagues import League, LeagueIndex
from poe_price.models import PriceEntry, PriceSnapshot

PRICES = {
    "orb of chance": PriceEntry(0.0001, 0.03, 0.002),
    "chaos orb": PriceEntry(0.04, 12, 1),
    "test": PriceEntry(0, 0, has_market_data=False),
}


class SearchTests(unittest.TestCase):
    def test_search_is_local_normalized_and_order_independent(self):
        snap = PriceSnapshot(PRICES, {})
        self.assertEqual([k for k, _ in market.search(snap, "CHANCE, Orb")], ["orb of chance"])
        self.assertEqual(market.search(snap, "missing"), [])
        self.assertEqual([k for k, _ in market.search(snap, "", "divine", True)],
                         ["chaos orb", "orb of chance", "test"])

    def test_stack_keeps_small_prices_and_marks_missing_rates(self):
        self.assertEqual(market.totals(PRICES["orb of chance"], 20), ("0.002", "0.6", "0.04"))
        self.assertEqual(market.totals(PRICES["test"], 4), ("—",) * 3)
        self.assertEqual(market.totals(PriceEntry(1, 2), 1), ("1", "2", "—"))


class MarketWindowTests(unittest.TestCase):
    def test_league_switch_and_paste(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        self.addCleanup(root.destroy)
        index = LeagueIndex((League("Standard", False),), (League(market.DEFAULT_LEAGUE, False),))
        data = "Item Class: Currency\nRarity: Currency\nChaos Orb\n--------\nStack Size: 5/20"
        with patch.object(market, "fetch_league_index", return_value=index), \
                patch("poe_price.repository.fetch_type", return_value=PRICES), \
                patch.object(root, "clipboard_get", return_value=data) as read:
            app = market.Market(root)
            end = time.monotonic() + 5
            while app.loading and time.monotonic() < end:
                root.update()
                time.sleep(0.01)
            self.assertFalse(app.loading)
            self.assertEqual(app.league.get(), "Standard")
            self.assertEqual(len(app.table.get_children()), 3)
            read.assert_not_called()
            app.paste()
            app.render()
            row, = app.table.get_children()
            self.assertEqual(app.table.set(row, "chaos"), "5")
            app.quantity.set("0")
            app.render()
            self.assertFalse(app.table.get_children())
            app.clear()
            app.sort("chaos")
            self.assertEqual(len(app.table.get_children()), 3)
            app.root.after_cancel(app.refresh_job)
