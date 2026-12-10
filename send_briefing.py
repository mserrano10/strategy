import os
import sys
import smtplib
import json
import urllib.request
import ssl
from datetime import datetime, timedelta, date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
BRUSSELS = ZoneInfo("Europe/Brussels")

# Decision day is the second day of the meeting, when the statement is
# released at 14:00 ET. Source: the Fed's FOMC calendars page
# (https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm),
# the 2026 list announced 9 Aug 2024, and the 2027 list revised 12 Nov 2026
# (https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm).
# 26–27 Oct 2027 is a monetary-policy strategy meeting and has no decision,
# so it is not in this list. A week outside 2026–2027 is reported as uncovered.
FOMC_DECISION_DATES = (
    date(2026, 1, 28),
    date(2026, 3, 18),
    date(2026, 4, 29),
    date(2026, 6, 17),
    date(2026, 7, 29),
    date(2026, 9, 16),
    date(2026, 10, 28),
    date(2026, 12, 9),
    date(2027, 1, 27),
    date(2027, 3, 17),
    date(2027, 4, 28),
    date(2027, 6, 9),
    date(2027, 7, 28),
    date(2027, 9, 15),
    date(2027, 11, 17),
)
FOMC_COVERED_START = date(2026, 1, 1)
FOMC_COVERED_END = date(2027, 12, 31)

# TSM is the listed ADR. TSMC is not a Yahoo symbol.
WATCHED = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "ASML", "TSM"]


def fetch_url(url):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, context=ctx, timeout=8) as resp:
        return resp.read().decode("utf-8")


def desk_today():
    return datetime.now(BRUSSELS).date()


def week_bounds(day):
    monday = day - timedelta(days=day.weekday())
    friday = monday + timedelta(days=4)
    return monday, friday


def fomc_for_week(day):
    """Which published FOMC decision, if any, falls in this Mon–Fri window."""
    monday, friday = week_bounds(day)
    if friday < FOMC_COVERED_START or monday > FOMC_COVERED_END:
        return {"state": "uncovered", "monday": monday, "friday": friday, "decisions": ()}
    hits = tuple(d for d in FOMC_DECISION_DATES if monday <= d <= friday)
    return {
        "state": "decision" if hits else "clear",
        "monday": monday,
        "friday": friday,
        "decisions": hits,
    }


def prior_week_bounds(asof):
    monday, _friday = week_bounds(asof)
    prev_monday = monday - timedelta(days=7)
    prev_friday = prev_monday + timedelta(days=4)
    return prev_monday, prev_friday


def prior_week_change(bars, asof):
    """Percent move from the prior week's first open to its last close.

    The call sale skips when that move is down more than 1%. A Monday holiday
    uses the first session that did print, still inside that Mon–Fri window.
    """
    start, end = prior_week_bounds(asof)
    window = [b for b in bars if b[0] is not None and start <= b[0] <= end and b[1] is not None and b[2] is not None]
    window.sort(key=lambda b: b[0])
    if not window:
        raise ValueError(f"no QQQ session between {start.isoformat()} and {end.isoformat()}")
    first_open = window[0][1]
    last_close = window[-1][2]
    if not first_open:
        raise ValueError("prior-week open was missing")
    pct = (last_close - first_open) / first_open * 100
    return {
        "pct": pct,
        "start": window[0][0],
        "end": window[-1][0],
        "open": first_open,
        "close": last_close,
    }


def prior_week_effect(pct):
    """Call-sale skip below −1%. A rise of 3% or more is a paper watch only."""
    if pct < -1.0:
        return "skip_call_sale"
    if pct >= 3.0:
        return "watch"
    return "none"


def bars_from_chart(payload):
    chart = payload.get("chart") or {}
    if chart.get("error"):
        raise RuntimeError(f"QQQ chart error: {chart['error']}")
    result = chart.get("result") or []
    if not result:
        raise RuntimeError("QQQ chart returned no result")
    timestamps = result[0].get("timestamp") or []
    quote = ((result[0].get("indicators") or {}).get("quote") or [{}])[0]
    opens = quote.get("open") or []
    closes = quote.get("close") or []
    bars = []
    for i, ts in enumerate(timestamps):
        if ts is None:
            continue
        opened = opens[i] if i < len(opens) else None
        closed = closes[i] if i < len(closes) else None
        bars.append((datetime.fromtimestamp(ts, ET).date(), opened, closed))
    if not bars:
        raise RuntimeError("QQQ chart returned no bars")
    return bars


def fetch_qqq_bars():
    # Daily bars, pre/post left off: the open is the 09:30 ET regular session
    # and the close is the 16:00 ET official close.
    url = "https://query1.finance.yahoo.com/v8/finance/chart/QQQ?range=1mo&interval=1d"
    return bars_from_chart(json.loads(fetch_url(url)))


def check_live_earnings(asof):
    """Earnings dates for the watched names. Failures stay in the failed list."""
    monday, friday = week_bounds(asof)
    flagged = []
    failed = []
    for ticker in WATCHED:
        try:
            url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{ticker}?modules=calendarEvents"
            data = json.loads(fetch_url(url))
            events = data.get("quoteSummary", {}).get("result", [{}])[0].get("calendarEvents", {})
            earnings_dates = events.get("earnings", {}).get("earningsDate", []) or []
            for entry in earnings_dates:
                if isinstance(entry, dict) and "raw" in entry:
                    e_date = datetime.fromtimestamp(entry["raw"], ET).date()
                    if monday <= e_date <= friday:
                        flagged.append(f"{ticker} ({e_date.strftime('%a')} {e_date.day} {e_date.strftime('%b')})")
                        break
        except Exception as exc:
            failed.append(f"{ticker} ({exc.__class__.__name__})")
    return flagged, failed


def _fmt_day(d):
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b %Y')}"


def fomc_line(fomc):
    if fomc["state"] == "decision":
        when = ", ".join(_fmt_day(d) for d in fomc["decisions"])
        return (
            f"[!] FED WEEK: FOMC decision {when} at 14:00 ET (20:00 Brussels). "
            "The put spread and the call sale trade as a normal week. No call buy."
        )
    if fomc["state"] == "uncovered":
        return (
            "[!] FOMC CALENDAR GAP: this Mon–Fri window is outside the hard-coded 2026–2027 decision list. "
            "Do not read this as “no FOMC”. The published January 25–26 2028 meeting is not in the list. "
            "26–27 Oct 2027 is a strategy meeting and is not a decision day."
        )
    return (
        "[ ] Fed week: no FOMC decision in this Mon–Fri window "
        f"({_fmt_day(fomc['monday'])} – {_fmt_day(fomc['friday'])}). "
        "Dates are the Fed's published 2026–2027 decision days, not a press-feed scan. "
        "26–27 Oct 2027 is a strategy meeting and is not a decision day."
    )


def prior_line(prior):
    if not prior.get("ok"):
        return (
            "[!] PRIOR WEEK FETCH FAILED: "
            f"{prior.get('error', 'unknown error')}. "
            "The call-sale check (09:30 ET regular open to 16:00 ET close, skip if down more than 1%) was not completed. "
            "This is not a clean reading."
        )
    pct = prior["pct"]
    span = f"{_fmt_day(prior['start'])} 09:30 ET open to {_fmt_day(prior['end'])} 16:00 ET close"
    effect = prior_week_effect(pct)
    if effect == "skip_call_sale":
        return (
            f"[!] PRIOR WEEK: {pct:.2f}% from {span}. "
            "Down more than 1%: skip the call sale. The put spread is not resized for this."
        )
    if effect == "watch":
        return (
            f"[ ] PRIOR WEEK: {pct:.2f}% from {span}. "
            "Paper watch only (up 3% or more). Not a trade, and not a reason to change size."
        )
    return (
        f"[ ] Prior week: {pct:.2f}% from {span}. "
        "Not down more than 1%. The call sale is not skipped for the prior week."
    )


def earnings_lines(flagged, failed):
    lines = []
    if failed:
        lines.append(
            "[!] EARNINGS FETCH FAILED for "
            + ", ".join(failed)
            + ". Do not read a missing name as “not reporting”."
        )
    if flagged:
        lines.append(
            "[ ] Earnings dates found: "
            + ", ".join(flagged)
            + ". Company earnings are not a put skip and do not change size."
        )
    elif not failed:
        lines.append(
            "[ ] Earnings: none of the watched names report this week ("
            + ", ".join(WATCHED)
            + "). Company earnings are not a put skip."
        )
    else:
        lines.append("[!] Earnings calendar is incomplete because a fetch failed. Company earnings are not a put skip.")
    return lines


def briefing_text(asof, fomc, prior, earnings_flagged, earnings_failed):
    earn = "\n ".join(earnings_lines(earnings_flagged, earnings_failed))
    return f"""====================================================================
 ATLAS WEALTH // MONDAY PRE-FLIGHT BRIEFING
====================================================================

[1] CALENDAR ({asof.isoformat()}, Brussels date)
--------------------------------------------------------------------
 {fomc_line(fomc)}
 [ ] CPI: not a skip, and it does not change size or the strike.
 {earn}
 {prior_line(prior)}

[2] PUT SPREAD — RUN ON THE CALCULATOR
--------------------------------------------------------------------
 Open: https://strategy.atlaswealth.cc/ic-calculator/

 Gap = 09:30 ET regular-session open ÷ 16:00 ET Friday close − 1.
 Do not use a pre-market print or an overnight print.
   up, or down less than 1%  →  3.00σ
   down 1% to 2%             →  3.25σ
   down 2% or more           →  skip the week

 VXN, first reading (about 15:45 Brussels / 09:45 ET) versus last Monday's
 opening reading: up 2.00 points or more → skip the put. No 3.25σ alternative.
 No other VXN level changes the put strike or the size.

 Strike: S × exp(0.5σ² − zσ), with σ = VXN/100 × 1.03 × √(DTE/365).
 DTE is calendar days to expiry: 4 on a Monday, 3 on a Tuesday, and one day
 fewer in a Thursday-expiry week. 0.0010782×VXN is only the DTE 4 constant.
 Round the put down. Buy the put $10 lower. Further out is allowed. Closer never.

 Credit is the mid. Mid below $0.08 → skip. One limit at the mid, never
 lowered below $0.08.

 No order if QQQ's last price is more than 1.0% below the 15:30 open.

 Cutoff 17:00 Brussels (11:00 ET; 16:00 Brussels in a clock-gap week).
 Cancel anything still working. A fill after the cutoff is a rule break.

 Size is the smaller of 105, account value × 17.5% ÷ $1,000 (round down),
 and cash on hand ÷ $1,000 (round down). One order. The sleep test can only
 lower it.

 Anything in the account that is not on the card: close it at the 15:30 open.
 That close is not a new trade.

[3] CALL SIDE
--------------------------------------------------------------------
 Call buy: 10-wide, 20 contracts, 1.5σ, round the long call up.
 Skip it if the gap is up 1% or more, VXN is under its 52-week median, QQQ is
 above both its 20-day and 50-day averages, it is the second week of a bounce,
 or the card names a do-nothing week (Fed week, a named election week, or a
 hard geopolitical deadline named before the week). A do-nothing week skips
 the call buy only.

 Call sale, only in a week the call buy is a skip: 10-wide at 1.8σ, round up.
 20 contracts, or 10 if opening VXN is above 30. Sell only if VXN is 20 or
 higher, the mid is $0.08 or higher, and the prior week (09:30 ET regular open
 to 16:00 ET close) was not down more than 1%. No 2-stop pause. Fed weeks trade as normal.
 The buy and the sale never run in the same week. The lottery is suspended
 and is not traded.

[4] AFTER THE FILL
--------------------------------------------------------------------
 Put spread and call sale: buy to close at $1.50, stop-market on the mark,
 good till cancelled, placed right after the fill. Do not move it.
 Thursday 21:45 Brussels (15:45 ET; 20:45 Brussels in a clock-gap week):
 close the put if QQQ is at or below the short strike × 1.01.
 Friday 21:45 Brussels (15:45 ET): close the call sale if QQQ is at or above
 the short call or within $1 below it.

====================================================================
"""


def gather(asof):
    problems = []
    try:
        measured = prior_week_change(fetch_qqq_bars(), asof)
        prior = {"ok": True, **measured}
    except Exception as exc:
        prior = {"ok": False, "error": f"{exc.__class__.__name__}: {exc}"}
        problems.append(prior["error"])

    try:
        flagged, failed = check_live_earnings(asof)
    except Exception as exc:
        flagged, failed = [], [f"earnings scan ({exc.__class__.__name__}: {exc})"]
    if failed:
        problems.append("earnings fetch failed for " + ", ".join(failed))

    fomc = fomc_for_week(asof)
    if fomc["state"] == "uncovered":
        problems.append("FOMC calendar does not cover this week")
    return fomc, prior, flagged, failed, problems


def send_email(asof=None):
    sender_email = os.environ.get("EMAIL_USER")
    sender_password = os.environ.get("EMAIL_PASS")
    recipient_email = os.environ.get("EMAIL_TO")

    if not sender_email or not sender_password or not recipient_email:
        print("Error: Missing EMAIL_USER, EMAIL_PASS, or EMAIL_TO environment variables.", file=sys.stderr)
        raise ValueError("Missing email credentials.")

    asof = asof or desk_today()
    fomc, prior, flagged, failed, problems = gather(asof)
    body = briefing_text(asof, fomc, prior, flagged, failed)
    subject = f"Atlas Wealth // Monday IC Pre-Flight Briefing ({asof.isoformat()})"

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender_email, sender_password)
    server.send_message(msg)
    server.quit()
    print("Briefing email sent.")
    if problems:
        print("ERROR: briefing data was incomplete:", file=sys.stderr)
        for problem in problems:
            print(" - " + problem, file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    send_email()
