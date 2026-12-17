"""ROIC, P/E, and P/FCF from SEC company-facts.

The screen is a coarse annual pass. ROIC is EBIT divided by the average of
invested capital at the start and the end of the fiscal year. Invested capital
is built only from consolidated us-gaap totals (company facts omit segment
breakdowns).

EBIT, in order, for that fiscal year:
  1. OperatingIncomeLoss.
  2. Income before interest expense, interest income, and tax, when that
     single tag is the one the company filed.
  3. Pretax income plus interest expense. Interest is InterestExpense, else
     InterestExpenseNonoperating, else InterestAndDebtExpense, else
     InterestExpenseDebt. Pretax is the ordinary pretax tag, else the
     pretax tag that also mentions equity-method earnings. If pretax is
     present and interest is not tagged, pretax income is used on its own.
     This step is skipped for financials (SIC 6000–6799) and whenever the
     filing reports InterestExpenseOperating, which is how banks present
     interest and is not an add-back to operating income.

Invested capital at a balance-sheet date:
  Equity
    + interest-bearing debt
    + finance-lease liabilities
    + operating-lease liabilities
    - cash and current marketable securities

  Equity is StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest,
  else StockholdersEquity, else CommonStockholdersEquity.

  Debt is DebtLongtermAndShorttermCombinedAmount when that tag is present,
  because it is already the long- and short-term total. Otherwise it is
  DebtAndCapitalLeaseObligations when that tag is present. Otherwise it is
  current debt plus noncurrent debt. Current debt is DebtCurrent when the
  company reports that rollup, and otherwise the sum of the current portion
  of long-term debt, short-term borrowings, commercial paper, and current
  notes payable, without counting two tags that repeat the same balance.
  Noncurrent debt is LongTermDebtNoncurrent, or LongTermDebt minus the
  current portion when the filing only reports the combined long-term total.

  Finance-lease liabilities are added unless debt was taken from
  DebtAndCapitalLeaseObligations, which already includes capital leases.
  Operating-lease liabilities are always added. They are the leased capital
  ASC 842 puts on the balance sheet, and they are not inside long-term debt.

  Cash is cash and cash equivalents, else the restricted-cash total when that
  is the only cash tag, plus current marketable securities (the first of
  MarketableSecuritiesCurrent, ShortTermInvestments, and
  AvailableForSaleSecuritiesCurrent). Missing debt or cash tags count as
  zero once equity is present. Missing equity means invested capital cannot
  be built.

The starting balance is the 10-K comparative instant dated just before the
fiscal year starts. The average is the arithmetic mean of the two dates.
A fiscal year here is 280 to 380 days, so a stub period is not treated as
the annual figure.

P/E is the latest price divided by diluted EPS from the latest annual 10-K
when that 10-K is the newest earnings statement. After a later 10-Q, P/E is
market cap divided by trailing four-quarter net income. Trailing dollars use
the year-to-date bridge: current year-to-date plus the prior fiscal year
minus the prior year-to-date for the same quarter. If diluted EPS is missing,
or it disagrees with market cap / net income by more than 3x (dual-class
stocks report one class's EPS against another class's price), P/E is market
cap / net income.

Free cash flow is cash from operations minus purchases of property and
equipment, or purchases of productive assets when that is the tag on the
10-K. The same trailing bridge is used. P/FCF is market cap / free cash flow.

Net income is the first tag that has the period: NetIncomeLoss, then
NetIncomeLossAvailableToCommonStockholdersBasic, then ProfitLoss.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import median

MIN_MARKET_CAP = 2_000_000_000
MIN_ROIC = 0.40
MAX_PE = 40.0
CHEAP_PE = 15.0
ONE_OFF_PE = 8.0
PFC_FLAG = 25.0
RD_RATIO = 0.10
TINY_DOLLARS = 10_000_000
TINY_ASSET_FRACTION = 0.01
FINANCIAL_SIC_LOW = 6000
FINANCIAL_SIC_HIGH = 6799
STALE_DAYS = 550
MIN_YEAR_DAYS = 280
MAX_YEAR_DAYS = 380
CACHE_VERSION = 2

EBIT_TAGS = (
    "OperatingIncomeLoss",
    "IncomeLossFromContinuingOperationsBeforeInterestExpenseInterestIncomeIncomeTaxesExtraordinaryItemsNoncontrollingInterestsNet",
)
PRETAX_TAGS = (
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
)
SPLIT_PRETAX_TAGS = (
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesForeign",
)
INTEREST_TAGS = (
    "InterestExpense",
    "InterestExpenseNonoperating",
    "InterestAndDebtExpense",
    "InterestExpenseDebt",
)
BANK_INTEREST_TAG = "InterestExpenseOperating"

EQUITY_TAGS = (
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "StockholdersEquity",
    "CommonStockholdersEquity",
    "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
    "PartnersCapital",
)
CASH_TAGS = (
    "CashAndCashEquivalentsAtCarryingValue",
    "CashAndCashEquivalents",
    "Cash",
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
)
STI_TAGS = (
    "MarketableSecuritiesCurrent",
    "ShortTermInvestments",
    "AvailableForSaleSecuritiesCurrent",
)
COMBINED_DEBT_TAGS = (
    "DebtLongtermAndShorttermCombinedAmount",
    "DebtAndCapitalLeaseObligations",
)
CURRENT_PART_TAGS = (
    "LongTermDebtCurrent",
    "ShortTermBorrowings",
    "CommercialPaper",
    "NotesPayableCurrent",
)
REVENUE_TAGS = (
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
    "RegulatedAndUnregulatedOperatingRevenue",
)
CAPEX_TAGS = (
    "PaymentsToAcquirePropertyPlantAndEquipment",
    "PaymentsToAcquireProductiveAssets",
    "PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets",
)
NET_INCOME_TAGS = (
    "NetIncomeLoss",
    "NetIncomeLossAvailableToCommonStockholdersBasic",
    "ProfitLoss",
)
ANNUAL_FORMS = ("10-K", "10-K/A")
QUARTER_FORMS = ("10-K", "10-K/A", "10-Q", "10-Q/A")
MONEY_TAGS = (
    set(EBIT_TAGS)
    | set(PRETAX_TAGS)
    | set(SPLIT_PRETAX_TAGS)
    | {BANK_INTEREST_TAG, "ResearchAndDevelopmentExpense", "Assets"}
    | set(INTEREST_TAGS)
    | set(EQUITY_TAGS)
    | set(CASH_TAGS)
    | set(STI_TAGS)
    | set(COMBINED_DEBT_TAGS)
    | set(CURRENT_PART_TAGS)
    | {
        "DebtCurrent",
        "LongTermDebtNoncurrent",
        "LongTermDebt",
        "FinanceLeaseLiabilityCurrent",
        "FinanceLeaseLiabilityNoncurrent",
        "FinanceLeaseLiability",
        "CapitalLeaseObligationsCurrent",
        "CapitalLeaseObligationsNoncurrent",
        "CapitalLeaseObligations",
        "OperatingLeaseLiabilityCurrent",
        "OperatingLeaseLiabilityNoncurrent",
        "OperatingLeaseLiability",
        "NetCashProvidedByUsedInOperatingActivities",
        "SalesRevenueGoodsNet",
        "SalesRevenueServicesNet",
    }
    | set(REVENUE_TAGS)
    | set(CAPEX_TAGS)
    | set(NET_INCOME_TAGS)
)
EPS_TAG = "EarningsPerShareDiluted"

# How far a comparative balance sheet may sit before the fiscal year starts.
PRIOR_BALANCE_SLACK_DAYS = 5


def _iso(value: str) -> date:
    return date.fromisoformat(value[:10])


def _days(start: str, end: str) -> int:
    return (_iso(end) - _iso(start)).days


def _filed_key(filed: str) -> str:
    return filed or ""


def parse_company_facts(payload: dict, today: date) -> dict:
    """Reduce a company-facts document to the annual, quarterly, and instant series."""
    cutoff = (today - timedelta(days=365 * 8)).isoformat()
    gaap = (payload.get("facts") or {}).get("us-gaap") or {}
    annual: dict[str, list[dict]] = {}
    quarter: dict[str, list[dict]] = {}
    instant: dict[str, list[dict]] = {}
    has_10k = False

    def keep(bucket: dict, tag: str, row: dict, key_fields: tuple[str, ...]) -> None:
        rows = bucket.setdefault(tag, [])
        key = tuple(row[field] for field in key_fields)
        for index, existing in enumerate(rows):
            if tuple(existing[field] for field in key_fields) == key:
                if _filed_key(row["filed"]) >= _filed_key(existing["filed"]):
                    rows[index] = row
                return
        rows.append(row)

    tags = [tag for tag in list(MONEY_TAGS) + [EPS_TAG] if tag in gaap]
    for tag in tags:
        units = gaap[tag].get("units") or {}
        wanted = "USD/shares" if tag == EPS_TAG else "USD"
        facts = units.get(wanted) or []
        for fact in facts:
            form = fact.get("form") or ""
            end = fact.get("end") or ""
            if not end or end < cutoff:
                continue
            val = fact.get("val")
            if val is None:
                continue
            start = fact.get("start")
            fp = fact.get("fp") or ""
            filed = fact.get("filed") or ""
            if start:
                if form not in QUARTER_FORMS:
                    continue
                span = _days(start, end)
                row = {
                    "end": end,
                    "start": start,
                    "val": float(val),
                    "filed": filed,
                    "fp": fp,
                }
                if form in ANNUAL_FORMS and fp == "FY" and MIN_YEAR_DAYS <= span <= MAX_YEAR_DAYS:
                    has_10k = True
                    keep(annual, tag, row, ("end",))
                elif fp in ("Q1", "Q2", "Q3", "Q4"):
                    keep(quarter, tag, row, ("end", "start"))
            elif form in ANNUAL_FORMS and fp == "FY":
                has_10k = True
                keep(instant, tag, {
                    "end": end,
                    "val": float(val),
                    "filed": filed,
                }, ("end",))

    return {
        "v": CACHE_VERSION,
        "cik": int(payload.get("cik") or 0),
        "entity": payload.get("entityName") or "",
        "has_10k": has_10k,
        "annual": annual,
        "quarter": quarter,
        "instant": instant,
    }


def _at(rows: list[dict] | None, end: str) -> float | None:
    if not rows:
        return None
    for row in rows:
        if row["end"] == end:
            return float(row["val"])
    return None


def _first_at(series: dict, tags: tuple[str, ...], end: str) -> tuple[float | None, str | None]:
    for tag in tags:
        value = _at(series.get(tag), end)
        if value is not None:
            return value, tag
    return None, None


def _instant_on(rows: list[dict] | None, target: date, slack_days: int) -> float | None:
    """Balance dated on target, or up to slack_days before it. Never after."""
    if not rows:
        return None
    best = None
    best_delta = None
    for row in rows:
        delta = (target - _iso(row["end"])).days
        if delta < 0 or delta > slack_days:
            continue
        if best_delta is None or delta < best_delta:
            best = float(row["val"])
            best_delta = delta
    return best


def _sum_unique(values: list[float]) -> float:
    """Sum parts, dropping a tag that repeats another tag's balance."""
    kept: list[float] = []
    for value in sorted(values, key=lambda item: abs(item), reverse=True):
        if any(abs(value - prior) <= max(1.0, 0.01 * abs(prior)) for prior in kept):
            continue
        kept.append(value)
    return sum(kept)


def capital_at(instant: dict, when: date) -> dict | None:
    """Invested capital on one balance-sheet date. None when equity is missing."""
    def get(tag: str) -> float | None:
        return _instant_on(instant.get(tag), when, 0)

    # Exact date first. Callers that want the prior comparative pass a date
    # a few days wide through capital_near.
    equity, equity_tag = None, None
    for tag in EQUITY_TAGS:
        equity = get(tag)
        if equity is not None:
            equity_tag = tag
            break
    if equity is None:
        return None

    combined = None
    combined_tag = None
    for tag in COMBINED_DEBT_TAGS:
        combined = get(tag)
        if combined is not None:
            combined_tag = tag
            break

    if combined is not None:
        debt = combined
        lease_already_in_debt = combined_tag == "DebtAndCapitalLeaseObligations"
    else:
        debt_current = get("DebtCurrent")
        if debt_current is not None:
            current = debt_current
        else:
            parts = [get(tag) for tag in CURRENT_PART_TAGS]
            present = [value for value in parts if value is not None]
            current = _sum_unique(present) if present else 0.0
        noncurrent = get("LongTermDebtNoncurrent")
        if noncurrent is None:
            long_term = get("LongTermDebt")
            portion = get("LongTermDebtCurrent")
            if long_term is None:
                noncurrent = 0.0
            elif portion is not None and long_term > portion:
                noncurrent = long_term - portion
            elif debt_current is not None and portion is None and long_term > debt_current:
                # No separate current portion. Subtracting DebtCurrent would
                # also remove commercial paper that is not inside LongTermDebt.
                noncurrent = long_term
            else:
                noncurrent = long_term
        debt = current + noncurrent
        lease_already_in_debt = False

    if lease_already_in_debt:
        finance = 0.0
    else:
        finance_current = get("FinanceLeaseLiabilityCurrent")
        if finance_current is None:
            finance_current = get("CapitalLeaseObligationsCurrent")
        finance_noncurrent = get("FinanceLeaseLiabilityNoncurrent")
        if finance_noncurrent is None:
            finance_noncurrent = get("CapitalLeaseObligationsNoncurrent")
        if finance_current is not None or finance_noncurrent is not None:
            finance = (finance_current or 0.0) + (finance_noncurrent or 0.0)
        else:
            finance = get("FinanceLeaseLiability")
            if finance is None:
                finance = get("CapitalLeaseObligations") or 0.0

    op_current = get("OperatingLeaseLiabilityCurrent")
    op_noncurrent = get("OperatingLeaseLiabilityNoncurrent")
    if op_current is not None or op_noncurrent is not None:
        operating = (op_current or 0.0) + (op_noncurrent or 0.0)
    else:
        operating = get("OperatingLeaseLiability") or 0.0

    cash = None
    for tag in CASH_TAGS:
        cash = get(tag)
        if cash is not None:
            break
    securities = None
    for tag in STI_TAGS:
        securities = get(tag)
        if securities is not None:
            break
    cash_missing = cash is None and securities is None
    cash_total = (cash or 0.0) + (securities or 0.0)
    assets = get("Assets")
    invested = equity + debt + finance + operating - cash_total
    return {
        "invested_capital": invested,
        "equity": equity,
        "equity_tag": equity_tag,
        "debt": debt,
        "finance_leases": finance,
        "operating_leases": operating,
        "cash": cash_total,
        "cash_missing": cash_missing,
        "assets": assets,
        "debt_tag": combined_tag or "components",
    }


def capital_near(instant: dict, target: date, slack_days: int = PRIOR_BALANCE_SLACK_DAYS) -> dict | None:
    """Invested capital on target or the closest prior date within the slack."""
    exact = capital_at(instant, target)
    if exact is not None:
        exact["as_of"] = target.isoformat()
        return exact
    for back in range(1, slack_days + 1):
        found = capital_at(instant, target - timedelta(days=back))
        if found is not None:
            found["as_of"] = (target - timedelta(days=back)).isoformat()
            return found
    return None


def ebit_for(annual: dict, end: str, allow_fallback: bool = True) -> tuple[float | None, str | None]:
    value, tag = _first_at(annual, EBIT_TAGS, end)
    if value is not None:
        basis = "OperatingIncomeLoss" if tag == "OperatingIncomeLoss" else "before interest and tax"
        return value, basis
    if not allow_fallback:
        return None, None
    pretax, _tag = _first_at(annual, PRETAX_TAGS, end)
    if pretax is None:
        parts = [value for tag in SPLIT_PRETAX_TAGS if (value := _at(annual.get(tag), end)) is not None]
        pretax = sum(parts) if parts else None
    if pretax is None:
        return None, None
    # Bank interest is an operating cost. A filing that reports more operating
    # interest than pretax income is not describing EBIT, so the add-back stops.
    bank_interest = _at(annual.get(BANK_INTEREST_TAG), end)
    if bank_interest is not None and abs(bank_interest) > max(abs(pretax), 1.0):
        return None, None
    interest, _tag = _first_at(annual, INTEREST_TAGS, end)
    if interest is None:
        return pretax, "pretax, interest not tagged"
    return pretax + interest, "pretax plus interest"


def revenue_for(annual: dict, end: str) -> float | None:
    value, _tag = _first_at(annual, REVENUE_TAGS, end)
    if value is not None:
        return value
    goods = _at(annual.get("SalesRevenueGoodsNet"), end)
    services = _at(annual.get("SalesRevenueServicesNet"), end)
    if goods is None and services is None:
        return None
    return (goods or 0.0) + (services or 0.0)


def _latest_row(rows: list[dict] | None) -> dict | None:
    if not rows:
        return None
    return max(rows, key=lambda row: (row["end"], _filed_key(row.get("filed") or "")))


def merge_tags(annual_or_quarter: dict, tags: tuple[str, ...]) -> list[dict]:
    """One series. The first tag that has a period wins, so fallbacks do not stack."""
    chosen: dict[tuple, dict] = {}
    for tag in tags:
        for row in annual_or_quarter.get(tag) or []:
            key = (row["end"], row.get("start"))
            if key not in chosen:
                chosen[key] = row
    return list(chosen.values())


def _closest(rows: list[dict], target: date, window: int, duration: int | None = None) -> dict | None:
    best = None
    best_gap = None
    for row in rows:
        gap = abs((_iso(row["end"]) - target).days)
        if gap > window:
            continue
        if duration is not None and abs(_days(row["start"], row["end"]) - duration) > 20:
            continue
        if best_gap is None or gap < best_gap:
            best = row
            best_gap = gap
    return best


def trailing_amount(annual_rows: list[dict], quarter_rows: list[dict]) -> tuple[float | None, str | None, str | None]:
    """Trailing dollars and the period end they run through.

    Returns (value, end, basis). Basis is "annual" or "ttm".
    """
    latest_annual = _latest_row(annual_rows)
    latest_quarter = _latest_row(quarter_rows)
    annual_end = latest_annual["end"] if latest_annual else ""
    quarter_end = latest_quarter["end"] if latest_quarter else ""
    if latest_annual and (not latest_quarter or quarter_end <= annual_end):
        return float(latest_annual["val"]), latest_annual["end"], "annual"
    if not latest_quarter:
        return None, None, None

    at_end = [row for row in quarter_rows if row["end"] == quarter_end]
    ytd = min(at_end, key=lambda row: row["start"])
    ytd_start = _iso(ytd["start"])
    prior_annual = None
    for row in annual_rows:
        delta = (ytd_start - _iso(row["end"])).days
        if 0 <= delta <= 10:
            if prior_annual is None or row["end"] > prior_annual["end"]:
                prior_annual = row
    prior_ytd = _closest(
        [row for row in quarter_rows if row["end"] < quarter_end],
        _iso(quarter_end) - timedelta(days=365),
        window=25,
        duration=_days(ytd["start"], ytd["end"]),
    )
    if prior_annual is not None and prior_ytd is not None:
        value = float(ytd["val"]) + float(prior_annual["val"]) - float(prior_ytd["val"])
        return value, quarter_end, "ttm"

    discrete = [
        row for row in quarter_rows
        if 70 <= _days(row["start"], row["end"]) <= 120
    ]
    by_end: dict[str, dict] = {}
    for row in discrete:
        current = by_end.get(row["end"])
        if current is None or _filed_key(row.get("filed") or "") >= _filed_key(current.get("filed") or ""):
            by_end[row["end"]] = row
    ordered = sorted(by_end.values(), key=lambda row: row["end"], reverse=True)
    if not ordered or ordered[0]["end"] != quarter_end:
        return None, None, None
    chain = [ordered[0]]
    for row in ordered[1:]:
        gap = (_iso(chain[-1]["end"]) - _iso(row["end"])).days
        if 70 <= gap <= 120:
            chain.append(row)
        if len(chain) == 4:
            break
    if len(chain) == 4:
        return sum(float(row["val"]) for row in chain), quarter_end, "ttm"
    return None, None, None


def _latest_annual_end(annual: dict) -> str | None:
    ends = []
    for tag in ("OperatingIncomeLoss", "NetIncomeLoss", "ProfitLoss", "Revenues", *EBIT_TAGS):
        for row in annual.get(tag) or []:
            ends.append(row["end"])
    if not ends:
        # Any annual duration fact means a 10-K year exists.
        for rows in annual.values():
            for row in rows:
                ends.append(row["end"])
    return max(ends) if ends else None


def _roic_year(facts: dict, end: str, start: str, allow_fallback: bool = True) -> dict | None:
    ebit, ebit_basis = ebit_for(facts["annual"], end, allow_fallback=allow_fallback)
    if ebit is None:
        return None
    end_capital = capital_near(facts["instant"], _iso(end), slack_days=3)
    # The comparative column is the instant just before this fiscal year opens.
    start_capital = capital_near(facts["instant"], _iso(start), slack_days=PRIOR_BALANCE_SLACK_DAYS)
    if end_capital is None or start_capital is None:
        return {"ebit": ebit, "ebit_basis": ebit_basis, "missing_capital": True, "end": end}
    average = (end_capital["invested_capital"] + start_capital["invested_capital"]) / 2.0
    if abs(average) < 1:
        return {
            "ebit": ebit,
            "ebit_basis": ebit_basis,
            "missing_capital": True,
            "zero_capital": True,
            "end": end,
            "end_capital": end_capital,
            "start_capital": start_capital,
        }
    return {
        "end": end,
        "start": start,
        "ebit": ebit,
        "ebit_basis": ebit_basis,
        "average": average,
        "roic": ebit / average,
        "end_capital": end_capital,
        "start_capital": start_capital,
        "missing_capital": False,
    }


def _annual_years(annual: dict) -> list[dict]:
    """Latest full fiscal years that have any annual duration fact, newest first."""
    by_end: dict[str, dict] = {}
    for rows in annual.values():
        for row in rows:
            current = by_end.get(row["end"])
            if current is None or row["start"] < current["start"]:
                by_end[row["end"]] = row
    return sorted(by_end.values(), key=lambda row: row["end"], reverse=True)


def is_financial(sic: int | None) -> bool:
    return sic is not None and FINANCIAL_SIC_LOW <= int(sic) <= FINANCIAL_SIC_HIGH


def capital_flag(average: float, assets: float | None) -> str | None:
    if average < 0:
        return "negative"
    threshold = TINY_DOLLARS
    if assets is not None and assets > 0:
        threshold = max(TINY_DOLLARS, TINY_ASSET_FRACTION * assets)
    if average <= threshold:
        return "tiny"
    return None


def choose_pe(price: float | None, eps: float | None, market_cap: float | None, net_income: float | None) -> tuple[float | None, str | None]:
    pe_eps = None
    if price is not None and eps not in (None, 0):
        pe_eps = price / eps
    pe_ni = None
    if market_cap is not None and net_income not in (None, 0):
        pe_ni = market_cap / net_income
    if pe_eps is not None:
        if pe_eps <= 0:
            return pe_eps, "price / diluted EPS"
        if pe_ni is not None and pe_ni > 0 and (pe_eps > 3 * pe_ni or pe_ni > 3 * pe_eps):
            return pe_ni, "market cap / net income"
        return pe_eps, "price / diluted EPS"
    if pe_ni is not None:
        return pe_ni, "market cap / net income"
    return None, None


def _money(value: float | None) -> int | None:
    if value is None:
        return None
    return int(round(value))


def _ratio(value: float | None) -> float | None:
    if value is None:
        return None
    return round(float(value), 6)


def evaluate(facts: dict, *, price: float | None, market_cap: float | None, sic: int | None, today: date) -> dict:
    """Score one company. `status` is pass, fail, or gap."""
    financial = is_financial(sic)
    if not facts.get("has_10k"):
        return {"status": "gap", "gap": "not_10k", "financial": financial}
    years = _annual_years(facts["annual"])
    if not years:
        return {"status": "gap", "gap": "not_10k", "financial": financial}
    latest = years[0]
    age = (today - _iso(latest["end"])).days
    if age > STALE_DAYS:
        return {"status": "gap", "gap": "stale_10k", "fiscal_year_end": latest["end"], "financial": financial}

    allow_fallback = not financial
    built = []
    for year in years[:7]:
        result = _roic_year(facts, year["end"], year["start"], allow_fallback=allow_fallback)
        if result is None:
            if not built:
                return {"status": "gap", "gap": "ebit", "fiscal_year_end": year["end"], "financial": financial}
            break
        if result.get("missing_capital"):
            if not built:
                return {
                    "status": "gap",
                    "gap": "invested_capital",
                    "fiscal_year_end": year["end"],
                    "financial": financial,
                    "zero_capital": bool(result.get("zero_capital")),
                }
            break
        built.append(result)
        if len(built) == 5:
            break
    if not built:
        return {"status": "gap", "gap": "ebit", "financial": financial}

    current = built[0]
    roics = [row["roic"] for row in built]
    end_capital = current["end_capital"]
    revenue = revenue_for(facts["annual"], current["end"])
    rd = _at(facts["annual"].get("ResearchAndDevelopmentExpense"), current["end"])
    rd_ratio = None
    if rd is not None and revenue not in (None, 0):
        rd_ratio = rd / revenue

    ni_annual = merge_tags(facts["annual"], NET_INCOME_TAGS)
    ni_quarter = merge_tags(facts["quarter"], NET_INCOME_TAGS)
    net_income, ni_end, ni_basis = trailing_amount(ni_annual, ni_quarter)
    eps_row = _latest_row(facts["annual"].get(EPS_TAG))
    eps = None
    if eps_row is not None:
        newest_earnings = ni_end or current["end"]
        if eps_row["end"] >= newest_earnings and eps_row["end"] >= current["end"]:
            eps = float(eps_row["val"])
    pe, pe_basis = choose_pe(price, eps, market_cap, net_income)

    cfo_annual = facts["annual"].get("NetCashProvidedByUsedInOperatingActivities") or []
    cfo_quarter = facts["quarter"].get("NetCashProvidedByUsedInOperatingActivities") or []
    capex_annual = merge_tags(facts["annual"], CAPEX_TAGS)
    capex_quarter = merge_tags(facts["quarter"], CAPEX_TAGS)
    cfo, _cfo_end, cfo_basis = trailing_amount(cfo_annual, cfo_quarter)
    capex, _capex_end, _capex_basis = trailing_amount(capex_annual, capex_quarter)
    fcf = None
    if cfo is not None and capex is not None:
        fcf = cfo - abs(capex)
    pfcf = None
    if fcf not in (None, 0) and market_cap is not None:
        pfcf = market_cap / fcf

    flag = capital_flag(current["average"], end_capital.get("assets"))
    flags = {
        "pe_under_15": pe is not None and 0 < pe < CHEAP_PE,
        "pfcf_under_25": pfcf is not None and 0 < pfcf < PFC_FLAG,
        "negative_capital": flag == "negative",
        "tiny_capital": flag == "tiny",
        "high_rd": rd_ratio is not None and rd_ratio >= RD_RATIO,
        "financial": financial,
        "possible_one_off": pe is not None and 0 < pe < ONE_OFF_PE,
    }
    row = {
        "fiscal_year_end": current["end"],
        "roic": _ratio(current["roic"]),
        "roic_median": _ratio(median(roics)),
        "roic_years": len(roics),
        "ebit": _money(current["ebit"]),
        "ebit_basis": current["ebit_basis"],
        "invested_capital_avg": _money(current["average"]),
        "invested_capital_end": _money(end_capital["invested_capital"]),
        "invested_capital_start": _money(current["start_capital"]["invested_capital"]),
        "equity": _money(end_capital["equity"]),
        "debt": _money(end_capital["debt"]),
        "finance_leases": _money(end_capital["finance_leases"]),
        "operating_leases": _money(end_capital["operating_leases"]),
        "cash": _money(end_capital["cash"]),
        "assets": _money(end_capital.get("assets")),
        "revenue": _money(revenue),
        "rd": _money(rd),
        "rd_ratio": _ratio(rd_ratio),
        "pe": _ratio(pe),
        "pe_basis": pe_basis,
        "eps": None if eps is None else round(eps, 4),
        "net_income": _money(net_income),
        "net_income_basis": ni_basis,
        "fcf": _money(fcf),
        "pfcf": _ratio(pfcf),
        "fcf_basis": cfo_basis if fcf is not None else None,
        "flags": flags,
        "financial": financial,
    }
    if current["roic"] > MIN_ROIC and pe is None:
        return {"status": "gap", "gap": "pe", "row": row, "financial": financial}
    passes = (
        current["roic"] > MIN_ROIC
        and pe is not None
        and 0 < pe < MAX_PE
        and market_cap is not None
        and market_cap >= MIN_MARKET_CAP
    )
    return {
        "status": "pass" if passes else "fail",
        "gap": None,
        "row": row,
        "financial": financial,
        "above_roic": current["roic"] > MIN_ROIC,
    }


def screen_thresholds() -> dict:
    return {
        "min_market_cap": MIN_MARKET_CAP,
        "min_roic": MIN_ROIC,
        "pe_above": 0,
        "pe_below": MAX_PE,
        "cheap_pe": CHEAP_PE,
        "one_off_pe": ONE_OFF_PE,
        "pfcf_below": PFC_FLAG,
        "rd_ratio": RD_RATIO,
        "tiny_dollars": TINY_DOLLARS,
        "tiny_asset_fraction": TINY_ASSET_FRACTION,
        "financial_sic": [FINANCIAL_SIC_LOW, FINANCIAL_SIC_HIGH],
        "stale_days": STALE_DAYS,
    }
