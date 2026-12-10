import unittest
from datetime import date

import send_briefing as sb


class FomcCalendar(unittest.TestCase):
    def test_december_2026_decision_week(self):
        for day in (date(2026, 12, 7), date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11)):
            found = sb.fomc_for_week(day)
            self.assertEqual(found["state"], "decision")
            self.assertEqual(found["decisions"], (date(2026, 12, 9),))

    def test_week_after_december_2026_is_clear(self):
        found = sb.fomc_for_week(date(2026, 12, 14))
        self.assertEqual(found["state"], "clear")
        self.assertEqual(found["decisions"], ())

    def test_october_2027_strategy_meeting_is_not_a_decision(self):
        found = sb.fomc_for_week(date(2027, 10, 25))
        self.assertEqual(found["state"], "clear")
        self.assertNotIn(date(2027, 10, 27), sb.FOMC_DECISION_DATES)

    def test_november_2027_decision(self):
        found = sb.fomc_for_week(date(2027, 11, 15))
        self.assertEqual(found["decisions"], (date(2027, 11, 17),))

    def test_2028_is_uncovered_and_loud(self):
        found = sb.fomc_for_week(date(2028, 1, 3))
        self.assertEqual(found["state"], "uncovered")
        line = sb.fomc_line(found)
        self.assertIn("FOMC CALENDAR GAP", line)
        self.assertNotIn("No FOMC decision flagged", line)
        self.assertNotIn("no FOMC", line.lower().replace("“no fomc”", ""))


class PriorWeek(unittest.TestCase):
    def test_uses_monday_open_to_friday_close(self):
        bars = [
            (date(2026, 11, 30), 650.0, 648.0),
            (date(2026, 12, 1), 649.0, 640.0),
            (date(2026, 12, 4), 641.0, 640.25),
        ]
        measured = sb.prior_week_change(bars, date(2026, 12, 7))
        self.assertEqual(measured["start"], date(2026, 11, 30))
        self.assertEqual(measured["end"], date(2026, 12, 4))
        self.assertAlmostEqual(measured["pct"], (640.25 - 650.0) / 650.0 * 100)

    def test_holiday_week_uses_the_first_printed_open(self):
        bars = [
            (date(2026, 12, 1), 100.0, 101.0),
            (date(2026, 12, 4), 101.0, 102.0),
        ]
        measured = sb.prior_week_change(bars, date(2026, 12, 7))
        self.assertEqual(measured["open"], 100.0)
        self.assertEqual(measured["close"], 102.0)

    def test_thresholds(self):
        self.assertEqual(sb.prior_week_effect(-1.01), "skip_call_sale")
        self.assertEqual(sb.prior_week_effect(-3.0), "skip_call_sale")
        self.assertEqual(sb.prior_week_effect(-1.0), "none")
        self.assertEqual(sb.prior_week_effect(2.99), "none")
        self.assertEqual(sb.prior_week_effect(3.0), "watch")

    def test_fetch_failure_is_loud(self):
        line = sb.prior_line({"ok": False, "error": "URLError: timed out"})
        self.assertIn("PRIOR WEEK FETCH FAILED", line)
        self.assertNotIn("Clean", line)
        self.assertNotIn("REDUCE", line)

    def test_down_week_does_not_resize_the_put(self):
        line = sb.prior_line({
            "ok": True, "pct": -3.0,
            "start": date(2026, 11, 30), "end": date(2026, 12, 4),
        })
        self.assertIn("skip the call sale", line)
        self.assertIn("not resized", line)
        self.assertNotIn("REDUCE", line)


class BriefingText(unittest.TestCase):
    def _body(self, asof, fomc_state="clear"):
        fomc = sb.fomc_for_week(asof)
        self.assertEqual(fomc["state"], fomc_state)
        prior = {
            "ok": True, "pct": -0.40,
            "start": date(2026, 11, 30), "end": date(2026, 12, 4),
        }
        return sb.briefing_text(asof, fomc, prior, [], [])

    def test_december_2026_names_the_decision_and_drops_old_thresholds(self):
        body = self._body(date(2026, 12, 7), "decision")
        self.assertIn("Wed 9 Dec 2026", body)
        self.assertIn("No call buy", body)
        self.assertNotIn("REDUCE SIZE", body)
        self.assertNotIn("REDUCE POSITION", body)
        self.assertNotIn("No FOMC decision flagged", body)
        self.assertNotIn("press_all", body)
        self.assertNotIn("TSMC", body)
        self.assertIn("TSM", body)
        for stale in ("2.9σ", "2.90", "2.2σ", "2.5σ", "VXN < 22", "3.0% of NAV", "BID/ASK"):
            self.assertNotIn(stale, body)
        for needed in ("3.00σ", "3.25σ", "1.5σ", "1.8σ", "$0.08", "17.5%", "105", "$1.50", "17:00", "2.00", "09:30 ET", "16:00 ET"):
            self.assertIn(needed, body)
        self.assertIn("pre-market", body)

    def test_earnings_failure_is_not_reported_as_none(self):
        fomc = sb.fomc_for_week(date(2026, 12, 14))
        prior = {"ok": False, "error": "URLError: timed out"}
        body = sb.briefing_text(date(2026, 12, 14), fomc, prior, [], ["TSM (URLError)"])
        self.assertIn("EARNINGS FETCH FAILED", body)
        self.assertIn("TSM", body)
        self.assertNotIn("None of Top-8", body)
        self.assertIn("PRIOR WEEK FETCH FAILED", body)

    def test_chart_payload_without_bars_raises(self):
        with self.assertRaises(RuntimeError):
            sb.bars_from_chart({"chart": {"result": []}})


class Dec7CallSale(unittest.TestCase):
    def test_rule_formula_rounds_up_to_690(self):
        import math
        spot = 646.74
        vxn = 32.88
        dte = 4
        sigma = (vxn / 100) * 1.03 * math.sqrt(dte / 365)
        raw = spot * math.exp(0.5 * sigma * sigma + 1.8 * sigma)
        self.assertAlmostEqual(sigma, 0.03545297, places=7)
        self.assertAlmostEqual(raw, 689.7907, places=3)
        self.assertEqual(math.ceil(raw - 1e-9), 690)
        # Same open and VXN with DTE 5 and no 1.03 factor rounds up to 694.
        other = (vxn / 100) * math.sqrt(5 / 365)
        other_raw = spot * math.exp(0.5 * other * other + 1.8 * other)
        self.assertEqual(math.ceil(other_raw - 1e-9), 694)


class CalculatorSurface(unittest.TestCase):
    def test_html_follows_the_rulebook(self):
        from pathlib import Path
        html = Path("ic-calculator/index.html").read_text()
        self.assertIn('atlas.ic-calculator.v4', html)
        self.assertNotIn('atlas.ic-calculator.v3', html)
        self.assertIn("zFloor: 3.00", html)
        self.assertIn("creditMin: 0.08", html)
        self.assertIn("vxnJump: 2", html)
        self.assertIn("floorStrike", html)
        self.assertIn("ceilStrike", html)
        self.assertIn("2026-12-09", html)
        self.assertNotIn("2027-10-27", html)
        self.assertNotIn("PUTS BLOCKED", html)
        self.assertNotIn("STAND DOWN", html)
        self.assertNotIn("Calls are off", html)
        self.assertNotIn("maxContracts", html)
        self.assertIn("2.90 reference", html)
        self.assertNotIn("2026-10-16", html)
        self.assertIn("09:30 ET regular-session open", html)
        self.assertIn("16:00 ET Friday close", html)
        self.assertIn("Pre-market and overnight prints are not used", html)
        self.assertNotIn("condor_rulebook", html)
        self.assertNotIn("The way of the Condor", html)


if __name__ == "__main__":
    unittest.main()
