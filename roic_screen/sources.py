"""SEC EDGAR and Yahoo Finance reads.

SEC asks for a descriptive User-Agent with a contact, and for a request rate
under 10 per second. Yahoo's quote endpoints currently require a browser
user agent and a crumb tied to a cookie. The two hosts are called with
different headers on purpose.
"""

from __future__ import annotations

import http.cookiejar
import io
import json
import ssl
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import date

SEC_USER_AGENT = "Atlas Wealth ROIC screen investors@atlaswealth.cc"
YAHOO_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
SEC_TICKERS = "https://www.sec.gov/files/company_tickers.json"
SEC_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
SEC_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_DATASET = "https://www.sec.gov/files/dera/data/financial-statement-data-sets/{year}q{quarter}.zip"

SSL_CTX = ssl.create_default_context()


class RateLimiter:
    def __init__(self, per_second: float):
        self.interval = 1.0 / per_second
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._next - now
            self._next = max(now, self._next) + self.interval
        if delay > 0:
            time.sleep(delay)


def _read(url: str, *, headers: dict, data: bytes | None = None, timeout: int = 90, opener=None) -> bytes:
    request = urllib.request.Request(url, data=data, headers=headers)
    open_fn = opener.open if opener is not None else urllib.request.urlopen
    kwargs = {"timeout": timeout}
    if opener is None:
        kwargs["context"] = SSL_CTX
    with open_fn(request, **kwargs) as response:
        return response.read()


def fetch_bytes(url: str, *, headers: dict, timeout: int = 90, attempts: int = 4, limiter: RateLimiter | None = None) -> bytes:
    delay = 1.0
    last = None
    for attempt in range(attempts):
        if limiter is not None:
            limiter.wait()
        try:
            return _read(url, headers=headers, timeout=timeout)
        except Exception as exc:
            last = exc
            status = getattr(exc, "code", None)
            if status is not None and 400 <= int(status) < 500 and int(status) != 429:
                raise
            if attempt + 1 < attempts:
                time.sleep(delay)
                delay *= 2
    raise RuntimeError(f"fetch failed for {url}: {last}")


def sec_headers() -> dict:
    return {"User-Agent": SEC_USER_AGENT, "Accept": "application/json,application/zip,*/*"}


def fetch_cik_map(limiter: RateLimiter) -> dict[str, int]:
    raw = fetch_bytes(SEC_TICKERS, headers=sec_headers(), limiter=limiter)
    payload = json.loads(raw)
    mapping = {}
    for row in payload.values():
        ticker = (row.get("ticker") or "").upper()
        cik = row.get("cik_str")
        if ticker and cik:
            mapping[ticker] = int(cik)
    return mapping


def fetch_company_facts(cik: int, limiter: RateLimiter) -> dict:
    url = SEC_FACTS.format(cik=f"{int(cik):010d}")
    raw = fetch_bytes(url, headers=sec_headers(), timeout=120, limiter=limiter)
    return json.loads(raw)


def fetch_submission(cik: int, limiter: RateLimiter) -> dict:
    url = SEC_SUBMISSIONS.format(cik=f"{int(cik):010d}")
    raw = fetch_bytes(url, headers=sec_headers(), timeout=60, limiter=limiter)
    return json.loads(raw)


def _dataset_exists(year: int, quarter: int) -> bool:
    url = SEC_DATASET.format(year=year, quarter=quarter)
    request = urllib.request.Request(url, method="HEAD", headers=sec_headers())
    try:
        with urllib.request.urlopen(request, context=SSL_CTX, timeout=30) as response:
            return response.status == 200
    except Exception:
        return False


def dataset_quarters(today: date, count: int = 2) -> list[tuple[int, int]]:
    """The newest published financial-statement data sets, newest first."""
    found = []
    year = today.year
    quarter = (today.month - 1) // 3 + 1
    for _ in range(8):
        if _dataset_exists(year, quarter):
            found.append((year, quarter))
            if len(found) >= count:
                break
        quarter -= 1
        if quarter == 0:
            quarter = 4
            year -= 1
    return found


def fetch_sic_map(today: date, limiter: RateLimiter, quarters: int = 2) -> dict[int, int]:
    """CIK to SIC from the latest SEC financial-statement data sets.

    A company is kept from the filing with the latest `filed` date, so a
    newer quarter replaces an older one.
    """
    best: dict[int, tuple[str, int]] = {}
    for year, quarter in dataset_quarters(today, quarters):
        url = SEC_DATASET.format(year=year, quarter=quarter)
        raw = fetch_bytes(url, headers=sec_headers(), timeout=180, limiter=limiter)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            with archive.open("sub.txt") as handle:
                header = handle.readline().decode("utf-8", "replace").rstrip("\n").split("\t")
                cik_i = header.index("cik")
                sic_i = header.index("sic")
                filed_i = header.index("filed")
                for line in handle:
                    parts = line.decode("utf-8", "replace").rstrip("\n").split("\t")
                    if len(parts) <= max(cik_i, sic_i, filed_i):
                        continue
                    sic_text = parts[sic_i].strip()
                    if not sic_text or not sic_text.isdigit():
                        continue
                    cik = int(parts[cik_i])
                    filed = parts[filed_i]
                    sic = int(sic_text)
                    current = best.get(cik)
                    if current is None or filed >= current[0]:
                        best[cik] = (filed, sic)
    return {cik: sic for cik, (_filed, sic) in best.items()}


class YahooClient:
    def __init__(self):
        self._jar = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=SSL_CTX),
            urllib.request.HTTPCookieProcessor(self._jar),
        )
        self._crumb = None
        self._lock = threading.Lock()

    def _open(self, url: str, data: bytes | None = None, headers: dict | None = None, timeout: int = 60) -> bytes:
        merged = {"User-Agent": YAHOO_USER_AGENT, "Accept": "application/json,text/plain,*/*"}
        if headers:
            merged.update(headers)
        return _read(url, headers=merged, data=data, timeout=timeout, opener=self._opener)

    def crumb(self) -> str:
        with self._lock:
            if self._crumb:
                return self._crumb
            try:
                self._open("https://fc.yahoo.com", timeout=30)
            except Exception:
                # The cookie is set on the 404 response Yahoo returns here.
                pass
            token = self._open("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=30)
            self._crumb = token.decode("utf-8", "replace").strip()
            if not self._crumb or self._crumb.startswith("{"):
                raise RuntimeError("Yahoo did not return a crumb")
            return self._crumb

    def listed_equities(self, min_market_cap: float) -> list[dict]:
        """US equities the screener places at or above the market-cap floor.

        The caller still applies the exchange, share-class, and cap tests.
        """
        crumb = self.crumb()
        quotes = []
        seen = set()
        offset = 0
        page_size = 250
        total = None
        while total is None or offset < total:
            if offset > 10000:
                break
            payload = {
                "size": page_size,
                "offset": offset,
                "sortField": "intradaymarketcap",
                "sortType": "desc",
                "quoteType": "EQUITY",
                "query": {
                    "operator": "AND",
                    "operands": [
                        {"operator": "EQ", "operands": ["region", "us"]},
                        {"operator": "gte", "operands": ["intradaymarketcap", int(min_market_cap)]},
                        {"operator": "eq", "operands": ["quoteType", "EQUITY"]},
                    ],
                },
            }
            url = "https://query1.finance.yahoo.com/v1/finance/screener?crumb=" + urllib.parse.quote(crumb)
            raw = self._open(
                url,
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
                timeout=60,
            )
            result = json.loads(raw)["finance"]["result"][0]
            total = int(result.get("total") or 0)
            page = result.get("quotes") or []
            if not page:
                break
            for quote in page:
                symbol = (quote.get("symbol") or "").upper()
                if not symbol or symbol in seen:
                    continue
                seen.add(symbol)
                price_time = quote.get("regularMarketTime")
                quotes.append({
                    "symbol": symbol,
                    "name": quote.get("shortName") or quote.get("longName") or symbol,
                    "exchange": quote.get("fullExchangeName") or "",
                    "quote_type": quote.get("quoteType") or "",
                    "market_cap": quote.get("marketCap"),
                    "price": quote.get("regularMarketPrice"),
                    "currency": quote.get("currency") or quote.get("financialCurrency"),
                    "price_time": int(price_time) if price_time else None,
                })
            offset += len(page)
            if len(page) < page_size:
                break
        return quotes
