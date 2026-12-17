"""Offline tests for the ROIC screen. No network."""

from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from roic_screen.facts import (
    capital_at,
    choose_pe,
    evaluate,
    parse_company_facts,
    trailing_amount,
)
from roic_screen.universe import is_common_symbol, select_universe

TODAY = date(2026, 12, 17)
ROOT = Path(__file__).resolve().parents[1]


def instant(end, val):
    return {"end": end, "val": val, "filed": "2026-02-01"}


def annual(end, start, val, filed="2026-02-01"):
    return {"end": end, "start": start, "val": val, "filed": filed, "fp": "FY"}


def quarter(end, start, val, fp="Q2", filed="2026-08-01"):
    return {"end": end, "start": start, "val": val, "filed": filed, "fp": fp}


class CapitalTests(unittest.TestCase):
    def test_apple_shaped_capital_does_not_double_count_debt(self):
        # Millions, the shape of Apple's FY2026 10-K: long-term debt is the
        # sum of the current and noncurrent portions, commercial paper and
        # leases sit outside it, and DebtCurrent is absent.
        instant_map = {
            "StockholdersEquity": [instant("2026-09-26", 112_093)],
            "CashAndCashEquivalentsAtCarryingValue": [instant("2026-09-26", 36_305)],
            "MarketableSecuritiesCurrent": [instant("2026-09-26", 20_417)],
            "LongTermDebtCurrent": [instant("2026-09-26", 9_906)],
            "LongTermDebtNoncurrent": [instant("2026-09-26", 68_208)],
            "LongTermDebt": [instant("2026-09-26", 78_114)],
            "CommercialPaper": [instant("2026-09-26", 1_997)],
            "FinanceLeaseLiabilityCurrent": [instant("2026-09-26", 700)],
            "FinanceLeaseLiabilityNoncurrent": [instant("2026-09-26", 756)],
            "OperatingLeaseLiabilityCurrent": [instant("2026-09-26", 1_554)],
            "OperatingLeaseLiabilityNoncurrent": [instant("2026-09-26", 11_358)],
            "Assets": [instant("2026-09-26", 404_548)],
        }
        built = capital_at(instant_map, date(2026, 9, 26))
        self.assertEqual(built["debt"], 9_906 + 1_997 + 68_208)
        self.assertEqual(built["finance_leases"], 700 + 756)
        self.assertEqual(built["operating_leases"], 1_554 + 11_358)
        self.assertEqual(built["cash"], 36_305 + 20_417)
        self.assertEqual(built["invested_capital"], 149_850)

    def test_debt_current_is_the_rollup(self):
        instant_map = {
            "StockholdersEquity": [instant("2026-01-25", 157_293)],
            "CashAndCashEquivalentsAtCarryingValue": [instant("2026-01-25", 10_605)],
            "DebtCurrent": [instant("2026-01-25", 999)],
            "LongTermDebtCurrent": [instant("2026-01-25", 999)],
            "LongTermDebtNoncurrent": [instant("2026-01-25", 7_469)],
            "LongTermDebt": [instant("2026-01-25", 8_468)],
            "OperatingLeaseLiability": [instant("2026-01-25", 2_944)],
            "Assets": [instant("2026-01-25", 206_803)],
        }
        built = capital_at(instant_map, date(2026, 1, 25))
        self.assertEqual(built["debt"], 8_468)
        self.assertEqual(built["invested_capital"], 157_293 + 8_468 + 2_944 - 10_605)

    def test_combined_debt_is_not_added_to_its_parts(self):
        instant_map = {
            "StockholdersEquity": [instant("2026-08-29", -2_502)],
            "DebtLongtermAndShorttermCombinedAmount": [instant("2026-08-29", 9_125)],
            "LongTermDebtNoncurrent": [instant("2026-08-29", 9_078)],
            "FinanceLeaseLiability": [instant("2026-08-29", 417)],
            "OperatingLeaseLiability": [instant("2026-08-29", 3_669)],
            "CashAndCashEquivalentsAtCarryingValue": [instant("2026-08-29", 326)],
            "Assets": [instant("2026-08-29", 21_630)],
        }
        built = capital_at(instant_map, date(2026, 8, 29))
        self.assertEqual(built["debt"], 9_125)
        self.assertEqual(built["invested_capital"], -2_502 + 9_125 + 417 + 3_669 - 326)

    def test_capital_lease_total_is_not_added_twice(self):
        instant_map = {
            "StockholdersEquity": [instant("2026-12-31", 100)],
            "DebtAndCapitalLeaseObligations": [instant("2026-12-31", 40)],
            "FinanceLeaseLiabilityCurrent": [instant("2026-12-31", 5)],
            "FinanceLeaseLiabilityNoncurrent": [instant("2026-12-31", 7)],
            "Cash": [instant("2026-12-31", 10)],
        }
        built = capital_at(instant_map, date(2026, 12, 31))
        self.assertEqual(built["debt"], 40)
        self.assertEqual(built["finance_leases"], 0)
        self.assertEqual(built["invested_capital"], 130)

    def test_missing_equity_cannot_build_capital(self):
        self.assertIsNone(capital_at({"Cash": [instant("2026-12-31", 5)]}, date(2026, 12, 31)))


class RuleTests(unittest.TestCase):
    def _facts(self, *, ebit=50, equity_end=80, equity_start=70, debt=30, cash=10,
               revenue=100, rd=None, eps=2.0, net_income=None, extra_annual=None,
               extra_instant=None, sic_year_end="2025-12-31"):
        start = "2025-01-01"
        prior = "2024-12-31"
        annual_map = {
            "OperatingIncomeLoss": [annual(sic_year_end, start, ebit)],
            "Revenues": [annual(sic_year_end, start, revenue)],
        }
        if net_income is not None:
            annual_map["NetIncomeLoss"] = [annual(sic_year_end, start, net_income)]
        if eps is not None:
            annual_map["EarningsPerShareDiluted"] = [annual(sic_year_end, start, eps)]
        if rd is not None:
            annual_map["ResearchAndDevelopmentExpense"] = [annual(sic_year_end, start, rd)]
        if extra_annual:
            annual_map.update(extra_annual)
        instant_map = {
            "StockholdersEquity": [instant(sic_year_end, equity_end), instant(prior, equity_start)],
            "LongTermDebtNoncurrent": [instant(sic_year_end, debt), instant(prior, debt)],
            "CashAndCashEquivalentsAtCarryingValue": [instant(sic_year_end, cash), instant(prior, cash)],
            "Assets": [instant(sic_year_end, 500), instant(prior, 500)],
        }
        if extra_instant:
            instant_map.update(extra_instant)
        return {"v": 1, "has_10k": True, "annual": annual_map, "quarter": {}, "instant": instant_map}

    def test_pass_requires_roic_above_40_and_pe_between_0_and_40(self):
        # Invested capital end = 80 + 30 - 10 = 100. Start = 70 + 30 - 10 = 90. Average 95.
        # EBIT 50 / 95 = 52.6%. Price 20 / EPS 2 = 10.
        scored = evaluate(self._facts(), price=20, market_cap=3_000_000_000, sic=7372, today=TODAY)
        self.assertEqual(scored["status"], "pass")
        self.assertGreater(scored["row"]["roic"], 0.40)
        self.assertEqual(scored["row"]["pe_basis"], "price / diluted EPS")
        self.assertTrue(scored["row"]["flags"]["pe_under_15"])
        self.assertFalse(scored["row"]["flags"]["possible_one_off"])

        low = evaluate(self._facts(ebit=30), price=20, market_cap=3_000_000_000, sic=7372, today=TODAY)
        self.assertEqual(low["status"], "fail")
        self.assertLessEqual(low["row"]["roic"], 0.40)

        rich = evaluate(self._facts(eps=0.4), price=20, market_cap=3_000_000_000, sic=7372, today=TODAY)
        self.assertEqual(rich["status"], "fail")
        self.assertGreaterEqual(rich["row"]["pe"], 40)

        loss = evaluate(self._facts(eps=-1), price=20, market_cap=3_000_000_000, sic=7372, today=TODAY)
        self.assertEqual(loss["status"], "fail")

    def test_flags(self):
        scored = evaluate(
            self._facts(eps=3, rd=10, revenue=100),
            price=21, market_cap=2_500_000_000, sic=6020, today=TODAY,
        )
        # P/E = 7. Flags: under 15, under 8, financial. R&D is exactly 10%.
        flags = scored["row"]["flags"]
        self.assertTrue(flags["pe_under_15"])
        self.assertTrue(flags["possible_one_off"])
        self.assertTrue(flags["high_rd"])
        self.assertTrue(flags["financial"])
        self.assertEqual(scored["status"], "pass")

        borderline = evaluate(
            self._facts(rd=9),
            price=20, market_cap=3_000_000_000, sic=5999, today=TODAY,
        )
        self.assertFalse(borderline["row"]["flags"]["high_rd"])
        self.assertFalse(borderline["row"]["flags"]["financial"])

        outside = evaluate(
            self._facts(),
            price=20, market_cap=3_000_000_000, sic=6800, today=TODAY,
        )
        self.assertFalse(outside["row"]["flags"]["financial"])

    def test_negative_and_tiny_capital_stay_measurable(self):
        negative = self._facts(equity_end=-50, equity_start=-40, debt=10, cash=5, ebit=-30)
        # End = -50 + 10 - 5 = -45. Start = -40 + 10 - 5 = -35. Average -40.
        # ROIC = -30 / -40 = 75%.
        scored = evaluate(negative, price=10, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["status"], "pass")
        self.assertTrue(scored["row"]["flags"]["negative_capital"])
        self.assertFalse(scored["row"]["flags"]["tiny_capital"])

        tiny = self._facts(equity_end=6, equity_start=6, debt=0, cash=0, ebit=5)
        # Average invested capital is 6, assets are 500, and 1% of assets is 5.
        # The tiny line is the greater of 10 and 5, so 6 is tiny only if the
        # fixture's units are millions and the threshold is $10 million.
        # Here the fixture numbers are the whole dollars of the test, so 6 is
        # below $10 million. EBIT 5 / 6 is above 40%.
        scored = evaluate(tiny, price=10, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["status"], "pass")
        self.assertTrue(scored["row"]["flags"]["tiny_capital"])

    def test_tiny_line_uses_one_percent_of_assets_when_that_is_larger(self):
        # Average capital 15_000_000, assets 2_000_000_000, 1% is 20_000_000.
        facts = self._facts(equity_end=20_000_000, equity_start=20_000_000, debt=0, cash=5_000_000, ebit=8_000_000)
        facts["instant"]["Assets"] = [
            instant("2025-12-31", 2_000_000_000),
            instant("2024-12-31", 2_000_000_000),
        ]
        scored = evaluate(facts, price=10, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertTrue(scored["row"]["flags"]["tiny_capital"])

    def test_pfcf_under_25_is_a_flag_not_a_pass_rule(self):
        facts = self._facts()
        facts["annual"]["NetCashProvidedByUsedInOperatingActivities"] = [annual("2025-12-31", "2025-01-01", 200)]
        facts["annual"]["PaymentsToAcquirePropertyPlantAndEquipment"] = [annual("2025-12-31", "2025-01-01", 50)]
        # FCF 150. Market cap 3e9 / 150 = 20_000_000, which is not under 25.
        # Use a small-dollar fixture: FCF is 200 - 50 = 150, cap 3_000.
        wide = evaluate(facts, price=20, market_cap=3_000, sic=5200, today=TODAY)
        self.assertEqual(wide["row"]["fcf"], 150)
        self.assertAlmostEqual(wide["row"]["pfcf"], 20.0)
        self.assertTrue(wide["row"]["flags"]["pfcf_under_25"])
        # The market-cap floor still applies, so this fixture does not pass.
        self.assertEqual(wide["status"], "fail")

        passed = evaluate(facts, price=20, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertFalse(passed["row"]["flags"]["pfcf_under_25"])
        self.assertEqual(passed["status"], "pass")

    def test_bank_interest_is_not_treated_as_ebit(self):
        facts = self._facts()
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["InterestExpenseOperating"] = [annual("2025-12-31", "2025-01-01", 90)]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"] = [
            annual("2025-12-31", "2025-01-01", 70)
        ]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=6020, today=TODAY)
        self.assertEqual(scored["gap"], "ebit")

    def test_nonoperating_interest_and_untagged_interest(self):
        facts = self._facts()
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"] = [
            annual("2025-12-31", "2025-01-01", 40)
        ]
        facts["annual"]["InterestExpenseNonoperating"] = [annual("2025-12-31", "2025-01-01", 10)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=2834, today=TODAY)
        self.assertEqual(scored["row"]["ebit"], 50)
        self.assertEqual(scored["row"]["ebit_basis"], "pretax plus interest")

        del facts["annual"]["InterestExpenseNonoperating"]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=2834, today=TODAY)
        self.assertEqual(scored["row"]["ebit"], 40)
        self.assertEqual(scored["row"]["ebit_basis"], "pretax, interest not tagged")

    def test_domestic_and_foreign_pretax_are_added_when_the_total_is_missing(self):
        facts = self._facts()
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"] = [
            annual("2025-12-31", "2025-01-01", 30)
        ]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesForeign"] = [
            annual("2025-12-31", "2025-01-01", 10)
        ]
        facts["annual"]["InterestExpense"] = [annual("2025-12-31", "2025-01-01", 10)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=1531, today=TODAY)
        self.assertEqual(scored["row"]["ebit"], 50)

    def test_small_operating_interest_does_not_block_the_fallback(self):
        facts = self._facts()
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"] = [
            annual("2025-12-31", "2025-01-01", 40)
        ]
        facts["annual"]["InterestExpense"] = [annual("2025-12-31", "2025-01-01", 10)]
        facts["annual"]["InterestExpenseOperating"] = [annual("2025-12-31", "2025-01-01", 1)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=2621, today=TODAY)
        self.assertEqual(scored["row"]["ebit"], 50)

        facts["annual"]["InterestExpenseOperating"] = [annual("2025-12-31", "2025-01-01", 80)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=2621, today=TODAY)
        self.assertEqual(scored["gap"], "ebit")

    def test_partners_capital_builds_invested_capital(self):
        facts = self._facts()
        facts["instant"]["StockholdersEquity"] = []
        facts["instant"]["PartnersCapital"] = [
            instant("2025-12-31", 80),
            instant("2024-12-31", 70),
        ]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=4922, today=TODAY)
        self.assertEqual(scored["status"], "pass")
        self.assertEqual(scored["row"]["equity"], 80)

    def test_financials_do_not_get_the_pretax_bridge(self):
        facts = self._facts()
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"] = [
            annual("2025-12-31", "2025-01-01", 40)
        ]
        facts["annual"]["InterestExpense"] = [annual("2025-12-31", "2025-01-01", 5)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=6020, today=TODAY)
        self.assertEqual(scored["gap"], "ebit")

    def test_pretax_plus_interest_is_the_fallback(self):
        facts = self._facts(ebit=50)
        del facts["annual"]["OperatingIncomeLoss"]
        facts["annual"]["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"] = [
            annual("2025-12-31", "2025-01-01", 40)
        ]
        facts["annual"]["InterestExpense"] = [annual("2025-12-31", "2025-01-01", 10)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["row"]["ebit"], 50)
        self.assertEqual(scored["row"]["ebit_basis"], "pretax plus interest")

    def test_missing_start_capital_is_a_gap(self):
        facts = self._facts()
        facts["instant"]["StockholdersEquity"] = [instant("2025-12-31", 80)]
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["gap"], "invested_capital")

    def test_stale_10k_is_a_gap(self):
        facts = self._facts(sic_year_end="2024-01-31")
        # The prior balance has to exist or this fails for a different reason.
        # evaluate checks staleness before capital, from the latest annual end.
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["gap"], "stale_10k")

    def test_no_10k_is_separate_from_an_ebit_gap(self):
        scored = evaluate(
            {"has_10k": False, "annual": {}, "quarter": {}, "instant": {}},
            price=20, market_cap=3_000_000_000, sic=None, today=TODAY,
        )
        self.assertEqual(scored["gap"], "not_10k")

    def test_dual_class_eps_disagreement_uses_market_cap_over_income(self):
        pe, basis = choose_pe(price=562, eps=53_599, market_cap=1_190_000_000_000, net_income=75_000_000_000)
        self.assertEqual(basis, "market cap / net income")
        self.assertAlmostEqual(pe, 1_190_000_000_000 / 75_000_000_000)

        pe, basis = choose_pe(price=100, eps=5, market_cap=21_000, net_income=1_000)
        self.assertEqual(basis, "price / diluted EPS")
        self.assertEqual(pe, 20)

    def test_five_year_median_uses_the_years_that_build(self):
        facts = self._facts(ebit=50, equity_end=100, equity_start=100, debt=0, cash=0)
        facts["annual"]["OperatingIncomeLoss"] += [
            annual("2024-12-31", "2024-01-01", 20),
            annual("2023-12-31", "2023-01-01", 80),
        ]
        for end in ("2023-12-31", "2022-12-31"):
            facts["instant"]["StockholdersEquity"].append(instant(end, 100))
            facts["instant"]["LongTermDebtNoncurrent"].append(instant(end, 0))
            facts["instant"]["CashAndCashEquivalentsAtCarryingValue"].append(instant(end, 0))
        scored = evaluate(facts, price=20, market_cap=3_000_000_000, sic=5200, today=TODAY)
        self.assertEqual(scored["row"]["roic_years"], 3)
        self.assertAlmostEqual(scored["row"]["roic"], 0.5)
        # 50%, 20%, 80%. The median is the middle year.
        self.assertAlmostEqual(scored["row"]["roic_median"], 0.5)


class TrailingTests(unittest.TestCase):
    def test_year_to_date_bridge_is_not_a_sum_of_the_ytd_and_the_quarter(self):
        annual_rows = [annual("2024-12-31", "2024-01-01", 100)]
        quarter_rows = [
            quarter("2025-06-30", "2025-01-01", 70, fp="Q2"),
            quarter("2025-06-30", "2025-04-01", 30, fp="Q2"),
            quarter("2024-06-30", "2024-01-01", 40, fp="Q2"),
        ]
        value, end, basis = trailing_amount(annual_rows, quarter_rows)
        self.assertEqual((value, end, basis), (130, "2025-06-30", "ttm"))

    def test_annual_wins_when_it_is_the_newest_statement(self):
        annual_rows = [annual("2025-12-31", "2025-01-01", 110)]
        quarter_rows = [quarter("2025-06-30", "2025-01-01", 70, fp="Q2")]
        value, end, basis = trailing_amount(annual_rows, quarter_rows)
        self.assertEqual((value, end, basis), (110, "2025-12-31", "annual"))

    def test_four_discrete_quarters_when_the_bridge_is_missing(self):
        quarter_rows = [
            quarter("2025-03-31", "2025-01-01", 10, fp="Q1"),
            quarter("2025-06-30", "2025-04-01", 20, fp="Q2"),
            quarter("2025-09-30", "2025-07-01", 30, fp="Q3"),
            quarter("2025-12-31", "2025-10-01", 40, fp="Q4"),
        ]
        value, end, basis = trailing_amount([], quarter_rows)
        self.assertEqual((value, end, basis), (100, "2025-12-31", "ttm"))


class ParseTests(unittest.TestCase):
    def test_latest_filing_wins_and_segments_are_not_required(self):
        payload = {
            "cik": 1,
            "entityName": "Example Inc.",
            "facts": {
                "us-gaap": {
                    "OperatingIncomeLoss": {
                        "units": {
                            "USD": [
                                {"end": "2025-12-31", "start": "2025-01-01", "val": 10, "fp": "FY",
                                 "form": "10-K", "filed": "2026-02-01"},
                                {"end": "2025-12-31", "start": "2025-01-01", "val": 12, "fp": "FY",
                                 "form": "10-K/A", "filed": "2026-04-01"},
                                {"end": "2025-12-31", "start": "2025-01-01", "val": 99, "fp": "FY",
                                 "form": "10-K", "filed": "2026-02-01"},
                                {"end": "2025-06-30", "start": "2025-01-01", "val": 4, "fp": "Q2",
                                 "form": "10-Q", "filed": "2025-08-01"},
                                {"end": "2025-06-30", "start": "2025-04-01", "val": 3, "fp": "Q2",
                                 "form": "10-Q", "filed": "2025-08-01"},
                                {"end": "2020-12-31", "start": "2020-01-01", "val": 1, "fp": "FY",
                                 "form": "20-F", "filed": "2021-03-01"},
                            ]
                        }
                    },
                    "StockholdersEquity": {
                        "units": {
                            "USD": [
                                {"end": "2025-12-31", "val": 80, "fp": "FY", "form": "10-K", "filed": "2026-02-01"},
                            ]
                        }
                    },
                }
            },
        }
        slim = parse_company_facts(payload, TODAY)
        self.assertTrue(slim["has_10k"])
        self.assertEqual(slim["annual"]["OperatingIncomeLoss"][0]["val"], 12)
        self.assertEqual(len(slim["quarter"]["OperatingIncomeLoss"]), 2)
        self.assertEqual(slim["instant"]["StockholdersEquity"][0]["val"], 80)


class UniverseTests(unittest.TestCase):
    def test_one_share_class_listed_common_stock_only(self):
        quotes = [
            {"symbol": "GOOGL", "name": "Alphabet Class A", "exchange": "NasdaqGS",
             "quote_type": "EQUITY", "market_cap": 3.4e12, "price": 280, "currency": "USD"},
            {"symbol": "GOOG", "name": "Alphabet Class C", "exchange": "NasdaqGS",
             "quote_type": "EQUITY", "market_cap": 3.3e12, "price": 275, "currency": "USD"},
            {"symbol": "BRK-B", "name": "Berkshire Hathaway", "exchange": "NYSE",
             "quote_type": "EQUITY", "market_cap": 1.2e12, "price": 560, "currency": "USD"},
            {"symbol": "BAC-PB", "name": "Bank of America Preferred", "exchange": "NYSE",
             "quote_type": "EQUITY", "market_cap": 5e9, "price": 25, "currency": "USD"},
            {"symbol": "XYZ", "name": "Foreign OTC", "exchange": "OTC Markets OTCPK",
             "quote_type": "EQUITY", "market_cap": 9e9, "price": 10, "currency": "USD"},
            {"symbol": "SMALL", "name": "Small Co", "exchange": "NYSE",
             "quote_type": "EQUITY", "market_cap": 1.5e9, "price": 8, "currency": "USD"},
            {"symbol": "WTF", "name": "Warrant Co Warrant", "exchange": "NasdaqGM",
             "quote_type": "EQUITY", "market_cap": 4e9, "price": 2, "currency": "USD"},
            {"symbol": "ORPHAN", "name": "No CIK Inc", "exchange": "NYSE",
             "quote_type": "EQUITY", "market_cap": 6e9, "price": 12, "currency": "USD"},
        ]
        cik = {"GOOGL": 1652044, "GOOG": 1652044, "BRK-B": 1067983, "BAC-PB": 70858}
        kept, missing = select_universe(quotes, cik)
        tickers = [row["ticker"] for row in kept]
        self.assertEqual(tickers, ["GOOGL", "BRK-B"])
        self.assertEqual(missing[0]["ticker"], "ORPHAN")
        self.assertTrue(is_common_symbol("BRK-B"))
        self.assertFalse(is_common_symbol("BAC-PB"))

    def test_pages_stay_unlinked_and_noindex(self):
        portal = (ROOT / "index.html").read_text()
        self.assertNotIn("roic-screen", portal)
        self.assertNotIn("/roic", portal)
        for relative in ("roic-screen/index.html", "roic-screen/dossier/index.html"):
            page = (ROOT / relative).read_text()
            self.assertIn('content="noindex, nofollow"', page)


if __name__ == "__main__":
    unittest.main()
