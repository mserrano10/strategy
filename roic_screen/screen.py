"""Build roic-screen/data.json.

The monthly Action runs this module. It keeps US-listed common stocks at or
above $2 billion, reads each issuer's company facts from SEC EDGAR, and
keeps the names with ROIC above 40% and a P/E above 0 and below 40.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

from roic_screen.facts import (
    CACHE_VERSION,
    evaluate,
    parse_company_facts,
    screen_thresholds,
)
from roic_screen.sources import (
    RateLimiter,
    YahooClient,
    fetch_cik_map,
    fetch_company_facts,
    fetch_sic_map,
    fetch_submission,
)
from roic_screen.universe import select_universe

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "roic-screen" / "data.json"
DEFAULT_CACHE = Path("/tmp/roic-screen-cache")


def _cache_path(cache: Path, cik: int) -> Path:
    return cache / f"{int(cik)}.json"


def load_or_fetch(cik: int, today: date, cache: Path, limiter: RateLimiter) -> dict:
    path = _cache_path(cache, cik)
    if path.exists():
        slim = json.loads(path.read_text())
        if slim.get("v") == CACHE_VERSION and slim.get("has_10k") is not None:
            return slim
    payload = fetch_company_facts(cik, limiter)
    slim = parse_company_facts(payload, today)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(slim))
    return slim


def _examples(rows: list[dict], limit: int = 40) -> list[dict]:
    ordered = sorted(rows, key=lambda row: -(row.get("market_cap") or 0))
    examples = []
    for row in ordered[:limit]:
        item = {
            "ticker": row["ticker"],
            "name": row.get("name") or row["ticker"],
            "market_cap": row.get("market_cap"),
        }
        if row.get("roic") is not None:
            item["roic"] = row["roic"]
        examples.append(item)
    return examples


def _load_json(path: Path, builder):
    if path.exists():
        return json.loads(path.read_text())
    value = builder()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return value


def build(*, out: Path, cache: Path, today: date, limit: int = 0, workers: int = 6) -> dict:
    limiter = RateLimiter(8)
    print("loading SEC ticker map", flush=True)
    cik_by_ticker = fetch_cik_map(limiter)
    print(f"tickers {len(cik_by_ticker)}", flush=True)
    print("loading SIC map", flush=True)
    sic_by_cik = _load_json(cache / "sic.json", lambda: fetch_sic_map(today, limiter))
    # JSON object keys are strings.
    sic_by_cik = {int(cik): int(sic) for cik, sic in sic_by_cik.items()}
    print(f"sic {len(sic_by_cik)}", flush=True)
    print("loading Yahoo universe", flush=True)
    quotes = _load_json(cache / "quotes.json", lambda: YahooClient().listed_equities(2_000_000_000))
    print(f"quotes {len(quotes)}", flush=True)
    universe, no_cik = select_universe(quotes, cik_by_ticker)
    universe_count = len(universe)
    if limit:
        universe = universe[:limit]
    print(f"universe {universe_count} scoring {len(universe)} no_cik {len(no_cik)}", flush=True)
    if len(universe) < 50 and not limit:
        raise RuntimeError(f"universe has only {len(universe)} names; refusing to write a partial screen")

    cache.mkdir(parents=True, exist_ok=True)
    results = []
    failures = []

    def one(company: dict) -> dict:
        try:
            slim = load_or_fetch(company["cik"], today, cache, limiter)
        except Exception as exc:
            return {"company": company, "error": str(exc)}
        sic = sic_by_cik.get(company["cik"])
        scored = evaluate(
            slim,
            price=company["price"],
            market_cap=company["market_cap"],
            sic=sic,
            today=today,
        )
        return {"company": company, "slim": slim, "sic": sic, "scored": scored}

    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, company) for company in universe]
        for future in as_completed(futures):
            done += 1
            item = future.result()
            if item.get("error"):
                failures.append(item)
            else:
                results.append(item)
            if done % 100 == 0 or done == len(universe):
                print(f"facts {done}/{len(universe)} failures {len(failures)}", flush=True)

    if not limit and failures and len(failures) > 0.25 * len(universe):
        raise RuntimeError(f"{len(failures)} of {len(universe)} company-facts reads failed")

    # Descriptions for names that pass, from the submissions endpoint.
    passers = []
    for item in results:
        if item["scored"]["status"] == "pass":
            passers.append(item)
    descriptions = {}
    for item in passers:
        cik = item["company"]["cik"]
        try:
            submission = fetch_submission(cik, limiter)
        except Exception as exc:
            print(f"sic description failed {item['company']['ticker']}: {exc}", flush=True)
            continue
        sic = submission.get("sic")
        if sic is not None and str(sic).isdigit():
            item["sic"] = int(sic)
            item["scored"]["financial"] = 6000 <= int(sic) <= 6799
            if item["scored"].get("row"):
                item["scored"]["row"]["flags"]["financial"] = item["scored"]["financial"]
                item["scored"]["row"]["financial"] = item["scored"]["financial"]
        descriptions[cik] = submission.get("sicDescription") or ""

    names = []
    gap_rows = {
        "ebit": [],
        "invested_capital": [],
        "pe": [],
        "stale_10k": [],
        "not_10k": [],
        "fetch": [],
    }
    above = 0
    failed_price = 0
    for item in results:
        company = item["company"]
        scored = item["scored"]
        base = {
            "ticker": company["ticker"],
            "name": company["name"],
            "market_cap": company["market_cap"],
            "financial": scored.get("financial"),
        }
        status = scored["status"]
        if status == "gap":
            if scored.get("row") and scored["row"].get("roic") is not None:
                base["roic"] = scored["row"]["roic"]
            if scored["gap"] == "pe":
                above += 1
            gap_rows[scored["gap"]].append(base)
            continue
        row = scored["row"]
        if scored.get("above_roic"):
            above += 1
            if status != "pass":
                failed_price += 1
        if status != "pass":
            continue
        sic = item.get("sic")
        description = descriptions.get(company["cik"]) or ""
        sector = f"{sic} {description}".strip() if sic else (description or None)
        names.append({
            "ticker": company["ticker"],
            "name": company["name"],
            "cik": company["cik"],
            "exchange": company["exchange"],
            "sic": sic,
            "sic_description": description or None,
            "sector": sector,
            "market_cap": round(company["market_cap"]),
            "price": round(company["price"], 4),
            **row,
        })

    for item in failures:
        company = item["company"]
        gap_rows["fetch"].append({
            "ticker": company["ticker"],
            "name": company["name"],
            "market_cap": company["market_cap"],
            "error": item["error"],
        })

    def split_financial(rows: list[dict]) -> tuple[list[dict], list[dict]]:
        financial = [row for row in rows if row.get("financial")]
        other = [row for row in rows if not row.get("financial")]
        return financial, other

    ebit_fin, ebit_other = split_financial(gap_rows["ebit"])
    ic_fin, ic_other = split_financial(gap_rows["invested_capital"])
    names.sort(key=lambda row: (-(row["roic"] or 0), row["ticker"]))
    price_times = [company["price_time"] for company in universe if company.get("price_time")]
    if price_times:
        price_as_of = datetime.fromtimestamp(max(price_times), timezone.utc).date().isoformat()
    else:
        price_as_of = today.isoformat()

    document = {
        "refreshed": today.isoformat(),
        "price_as_of": price_as_of,
        "thresholds": screen_thresholds(),
        "sources": {
            "filings": "SEC EDGAR company facts, us-gaap, latest annual 10-K",
            "prices": "Yahoo Finance",
            "sic": "SEC financial statement data sets, with submission descriptions for names that pass",
        },
        "universe": {
            "quotes": len(quotes),
            "listed_common_at_least_2b": universe_count,
            "limited_to": limit or None,
            "no_cik": len(no_cik),
            "fetch_failed": len(failures),
        },
        "counts": {
            "pass": len(names),
            "roic_above_40": above,
            "roic_above_40_missed_pe": failed_price,
            "pe_unbuilt": len(gap_rows["pe"]),
            "not_10k_filer": len(gap_rows["not_10k"]),
            "stale_10k": len(gap_rows["stale_10k"]),
            "ebit_unbuilt": len(gap_rows["ebit"]),
            "ebit_unbuilt_financial": len(ebit_fin),
            "ebit_unbuilt_other": len(ebit_other),
            "invested_capital_unbuilt": len(gap_rows["invested_capital"]),
            "invested_capital_unbuilt_financial": len(ic_fin),
            "invested_capital_unbuilt_other": len(ic_other),
            "fetch_failed": len(failures),
        },
        "gap_examples": {
            "no_cik": _examples(no_cik),
            "ebit_unbuilt_other": _examples(ebit_other),
            "ebit_unbuilt_financial": _examples(ebit_fin, 15),
            "invested_capital_unbuilt": _examples(gap_rows["invested_capital"]),
            "pe_unbuilt": _examples(gap_rows["pe"]),
            "stale_10k": _examples(gap_rows["stale_10k"], 15),
            "fetch_failed": _examples(gap_rows["fetch"], 15),
        },
        "names": names,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_suffix(out.suffix + ".tmp")
    temporary.write_text(json.dumps(document, indent=2) + "\n")
    temporary.replace(out)
    print(
        f"wrote {out} pass {len(names)} ebit_gap {len(gap_rows['ebit'])} "
        f"ic_gap {len(gap_rows['invested_capital'])}",
        flush=True,
    )
    return document


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Refresh the ROIC screen JSON.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--limit", type=int, default=0, help="Score only the largest N names. For a trial run.")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--today", default="", help="ISO date. Defaults to today, UTC.")
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.today) if args.today else datetime.now(timezone.utc).date()
    try:
        build(out=args.out, cache=args.cache, today=today, limit=args.limit, workers=args.workers)
    except Exception:
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
