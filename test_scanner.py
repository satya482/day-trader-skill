import unittest
from scanner import assess, local, STEP


class Signals(unittest.TestCase):
    def setUp(self):
        self.start = local("2026-12-21T09:15")
        self.now = self.start + 4*STEP
        self.days = [(self.start - i*288*STEP).date() for i in range(1,15)
                     if (self.start - i*288*STEP).weekday()<5]
        self.rows = []
        for day in self.days + [self.start.date()]:
            for i in range(4):
                self.rows.append(dict(date=self.start.replace(day=day.day)+i*STEP,
                                      high=101,low=99,close=100,
                                      volume=100 if day in self.days else 150))
        self.rows[-1].update(high=103,close=102)

    def result_for(self):
        return assess(self.rows, self.now, self.days)

    def test_threshold(self):
        self.assertIn("LONG_PAPER", self.result_for())
        self.rows[-1]["volume"] -= 1
        self.assertEqual(self.result_for(), "FILTERED")

    def test_short(self):
        self.rows[-1].update(low=97,close=98,high=100)
        self.assertIn("SHORT_PAPER", self.result_for())

    def test_vwap(self):
        self.rows[-1].update(high=150)
        self.assertEqual(self.result_for(), "FILTERED")

    def test_gap(self):
        self.rows.pop(0)
        self.assertEqual(self.result_for(), "MISSING_BAR")

    def test_forming_and_repeat(self):
        for d in self.days + [self.start.date()]:
            self.rows.append(dict(self.rows[-1],date=self.now.replace(day=d.day)))
        self.assertIn("LONG_PAPER", self.result_for())
        self.now += STEP
        self.assertEqual(self.result_for(), "PRIOR_BREAK")

    def test_close(self):
        self.now = self.now.replace(hour=15)
        self.assertEqual(self.result_for(), "CLOSED")

    def test_sdk(self):
        from kiteconnect import KiteConnect
        from unittest.mock import patch
        from scanner import live
        client = KiteConnect(api_key="fixture")
        candles = [[r["date"].strftime("%Y-%m-%dT%H:%M:%S%z"),100,r["high"],
                    r["low"],r["close"],r["volume"]] for r in self.rows]
        with patch.object(client, "_get", return_value={"candles": candles}), \
             patch("scanner.datetime", wraps=type(self.now)) as clock, \
             patch("builtins.print") as output:
            clock.now.return_value = self.now
            live(client, {"TEST":1}, ["TEST"], self.days, self.now, 1.5)
            self.assertIn("LONG_PAPER", output.call_args.args[1])
