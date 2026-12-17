"""US-listed common-stock universe at or above $2 billion.

Prices and market cap come from the quote source. CIKs come from the SEC
ticker file. One share class is kept per CIK, the class with the larger
market cap. OTC quotations, preferred shares, warrants, units, and rights
are not in the universe.
"""

from __future__ import annotations

import re

from roic_screen.facts import MIN_MARKET_CAP

LISTED_EXCHANGES = frozenset({
    "NYSE",
    "NasdaqGS",
    "NasdaqGM",
    "NasdaqCM",
    "NYSE American",
    "Cboe US",
    "TXSE",
})

_PREFERRED = re.compile(r"([-.]P[A-Z]?|[-.]PR[A-Z]?)$")
_WARRANT = re.compile(r"([-.]W|[-.]WS|[-.]WT)$")
_UNIT_OR_RIGHT = re.compile(r"([-.]U|[-.]UN|[-.]R)$")


def ticker_forms(symbol: str) -> tuple[str, ...]:
    text = (symbol or "").upper().strip()
    dashed = text.replace(".", "-")
    dotted = text.replace("-", ".")
    forms = []
    for item in (text, dashed, dotted):
        if item and item not in forms:
            forms.append(item)
    return tuple(forms)


def is_common_symbol(symbol: str) -> bool:
    text = (symbol or "").upper().strip()
    if not text or " " in text:
        return False
    if _PREFERRED.search(text) or _WARRANT.search(text) or _UNIT_OR_RIGHT.search(text):
        return False
    return True


def is_common_name(name: str) -> bool:
    text = (name or "").lower()
    if "warrant" in text or "preferred" in text:
        return False
    if "depositary share" in text:
        return False
    if text.endswith(" unit") or text.endswith(" units"):
        return False
    if " rights" in text or text.endswith(" right"):
        return False
    return True


def lookup_cik(symbol: str, cik_by_ticker: dict[str, int]) -> int | None:
    for form in ticker_forms(symbol):
        cik = cik_by_ticker.get(form)
        if cik:
            return int(cik)
    return None


def select_universe(quotes: list[dict], cik_by_ticker: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Return (one row per company, quotes that had no CIK).

    Each kept row has ticker, name, cik, price, market_cap, exchange.
    """
    no_cik = []
    by_cik: dict[int, dict] = {}
    for quote in quotes:
        symbol = (quote.get("symbol") or "").upper()
        exchange = quote.get("exchange") or ""
        if exchange not in LISTED_EXCHANGES:
            continue
        if (quote.get("quote_type") or "EQUITY") != "EQUITY":
            continue
        currency = quote.get("currency")
        if currency and currency != "USD":
            continue
        market_cap = quote.get("market_cap")
        price = quote.get("price")
        if market_cap is None or market_cap < MIN_MARKET_CAP:
            continue
        if price is None or price <= 0:
            continue
        name = quote.get("name") or symbol
        if not is_common_symbol(symbol) or not is_common_name(name):
            continue
        cik = lookup_cik(symbol, cik_by_ticker)
        if not cik:
            no_cik.append({
                "ticker": symbol,
                "name": name,
                "market_cap": market_cap,
                "exchange": exchange,
            })
            continue
        row = {
            "ticker": symbol,
            "name": name,
            "cik": cik,
            "price": float(price),
            "market_cap": float(market_cap),
            "exchange": exchange,
            "price_time": quote.get("price_time"),
        }
        current = by_cik.get(cik)
        if current is None or row["market_cap"] > current["market_cap"]:
            by_cik[cik] = row
    kept = sorted(by_cik.values(), key=lambda row: (-row["market_cap"], row["ticker"]))
    no_cik.sort(key=lambda row: -row["market_cap"])
    return kept, no_cik
