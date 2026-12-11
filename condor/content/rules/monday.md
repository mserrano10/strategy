Times below are Brussels in a normal week. Anchor the week to US Eastern time: open 09:30 ET, first [[vxn|VXN]] reading about 09:45 ET, Thursday check and expiry-day close at 15:45 ET. In the three to four [[clock-gap|clock-gap weeks]] a year, every Brussels time is one hour earlier. QQQ options keep trading to 16:15 ET. Expiry settles on the 16:00 ET close. The 15:45 ET action times stay valid.

| When | What happens |
| --- | --- |
| About 10:00 | The [[card|Monday card]] arrives with provisional readings (pre-market QQQ, Friday's closing VXN). No card, no new trade that week. |
| 13:30–15:25 (07:30–09:25 ET) | Cboe pre-market session for QQQ options. Limit orders only. Stop orders are not accepted. This rulebook does not use it. |
| 15:30 (09:30 ET) | Regular open. All checks use this open. Confirm QQQ's opening price and the [[gap]] versus Friday's close. |
| About 15:45 (09:45 ET) | First VXN reading. Compare it with last Monday's opening reading. |
| After both checks | Enter the put spread, then place the stop at once. |

<!-- rule:session -->

Work the entry in this order. Do not reorder it.

1. **Card.** Confirm the card's provisional QQQ and VXN at the 15:30 open. No card, no new trade. Protective exits still apply.
2. **Gap.** Compare QQQ's official 09:30 ET open with Friday's official 16:00 ET close and pick the distance from the gap rule.
3. **VXN.** First reading up 2.00 points or more versus last Monday's opening reading means skip the week.
4. **Strike.** Work out the short strike from the 15:30 open and the 15:45 VXN. Round it down to the whole dollar. Buy the put $10 lower. Further out is allowed. Closer is never allowed. The strike is never recomputed or moved after the order is placed. If the credit at this strike is below $0.08, skip. Never move the strike closer to reach the credit.
5. **Size.** The number printed on the Monday card, never more. If a pause is in force, skip.
6. **Credit and order.** One limit order at the mid, for the whole size, never split. The limit is never lowered below $0.08.
7. **Stop.** Check the order before sending: the short strike is the card strike or lower. If it is higher, do not send. No order before the first VXN reading is on the card. Place the $1.50 stop on the whole spread right after the fill. Leave it untouched.
8. **Log, then the call side.** Log the research quotes after the stop is placed. Logging never delays or replaces an order. Then do what the card says for the call side: buy, sell, or nothing.

<!-- rule:gap -->

The gap is QQQ's official regular-session open at 09:30 ET against Friday's official 16:00 ET close. Never a pre-market, overnight, or 20:00 ET price.

- Up, or gap down of less than 1%: trade at 3.00σ.
- Gap down of 1% to 2%: trade further out, at 3.25σ.
- Gap down of 2% or more: skip the week.

These three lines, together with the VXN skip, the credit floor, a missed entry, and the pauses, are the only reasons to skip the put spread. CPI weeks and company earnings weeks are not put skips. One hundred and twelve other named skip rules were tested and none held up.

:::caveat
A gap down of 2% or more showed far more strike touches (12.5% against 1.1%), but the sample is 16 weeks. Gaps down of 1% to 2% were risky at the old, closer distance (57 weeks) and are treated as fine further out. The sample is small. This revision does not set a separate retest date for the gap lines.
:::

<!-- rule:vxn -->

Compare the first VXN reading, about 15:45 Brussels (09:45 ET), with last Monday's opening reading.

Up 2.00 points or more means skip the week. There is no 3.25σ alternative. Up exactly 2.00 is already a skip.

No other VXN level, and no VXN regime, skips the put, moves the strike, or changes the size. The call sale has its own floor: it is not opened when opening VXN is under 20, and its size drops from 20 contracts to 10 when opening VXN is above 30. That is a call-sale rule, not a put rule.

<!-- rule:distance -->

The normal distance is 3.00σ. After a gap down of 1% to 2% it is 3.25σ. Never closer than the distance the gap rule sets. Further out is allowed. The backtests used the sigma strike, not a further strike.

Going further out as a standing rule was tested. With the $0.08 floor, 3.25σ and beyond trade only a handful of weeks a year. Widening is not used.

<!-- rule:formula -->

The short put strike is the strike the backtests use:

```formula
short strike = S × exp(0.5σ² − zσ)
σ = VXN ÷ 100 × 1.03 × √(DTE ÷ 365)
```

S is QQQ at the entry-day open. VXN is the opening reading, not the chain's headline implied volatility. [[dte|DTE]] is calendar days to the week's expiry: 4 on a normal Monday, 3 on a Tuesday in a normal week, and one day fewer when expiry is Thursday. z is 3.00, or 3.25 after a gap down of 1% to 2%. Round the put strike down to the whole dollar. Buy the put $10 lower.

The same sigma is used on the call side. A long call strike uses a plus sign, `S × exp(0.5σ² + zσ)`, and is rounded up.

Shortcut, same formula, for the days this book actually has. Pick the row by DTE, never by the weekday name. There is no DTE 5 row.

| DTE | When | σ = VXN × | 1σ at VXN 30 |
| --- | --- | --- | --- |
| 4 | Monday entry, Friday expiry | 0.0010782 | 3.23% |
| 3 | Tuesday in a normal week, or Monday in a Thursday-expiry week | 0.0009338 | 2.80% |
| 2 | Tuesday in a Thursday-expiry week | 0.0007624 | 2.29% |

The constants are rounded to 7 places. DTE 4 is exactly 0.00107825. That rounding moves the unrounded strike by less than $0.01. After whole-dollar rounding the strike can differ by $1 about once in 250 Mondays. If the calculator is on a boundary, use the exact constant.

The +0.5σ² term is what makes this the strike where the Black–Scholes put delta is about 0.0013 at 3σ, with rates and dividends at zero. The model's chance of finishing below it is a little higher, about 0.15%. Leaving the term out moves the strike about $0.30 lower at VXN 20 and about $1 lower at VXN 40, which is further from the price, not closer.

The 1.03 roughly adds the Friday session. Monday's open to Friday's close is 4 days and 6.5 hours, and √(4.27 ÷ 4) = 1.033. The rule uses 1.03 at every DTE.

Worked at VXN 30 and a normal Monday, 1σ is about 3.2% of price. The [strike calculator](/ic-calculator/) is a separate tool. Where it disagrees with this page, this page is the rule.

:::caveat
VXN is not the volatility of the strike being traded. Out-of-the-money QQQ puts trade at a higher implied volatility. In 69 real fills near 3σ the put's own implied volatility was about 1.38 × VXN. At that volatility the strike is only about 2.2 of its own standard deviations away, and the market prices at least about a 1.3% chance of finishing below it. In 2010–2026 QQQ finished below the 3σ line in 0.8% of weeks. The formula treats weekly moves as bell-shaped. The stop, the skips and the size cap are there for the tail the bell curve misses.
:::

<!-- rule:credit -->

Credit is the mid of the spread when the order is placed. Trade only at a mid of $0.08 or higher. Below $0.08, skip the week. Place one limit at the mid. Never lower the limit below $0.08. Never move the strike closer to reach $0.08.

The calculator's own minimum is about $0.05 (about $0.049 at 3.00σ and $0.031 at 3.25σ). Ignore it. The floor here is $0.08.

<!-- rule:window -->

No order before the first VXN reading is on the card. An order sent before that reading is a rule break.

No order if QQQ's last price is more than 1.0% below the 15:30 (09:30 ET) open. Skip the week and log the reason.

At the cutoff, 17:00 Brussels (11:00 ET) on the entry day, or 16:00 Brussels in a clock-gap week, cancel any unfilled order and skip the week. A fill after the cutoff is a rule break, logged and reported the same day.

A partial fill at the cutoff is not a miss. Cancel the rest the same minute, place the $1.50 stop for the filled number only, and do not add. A fill of zero is a miss. Log the contracts ordered, the contracts filled, and the time the rest was cancelled.

The same cutoff applies to the put spread, the call buy and the call sale.

:::caveat
The cutoff is 1.5 hours after the 15:30 open. The strike is fixed from that open and the 15:45 VXN and is not recomputed, so a fill late in the window can sit closer than 3.00σ to the live price. Backtests enter at the open. The 1.0% line is up for testing and has not been run. The written test uses QQQ's price at 11:00 ET, which is the cutoff, not Monday's close. It needs intraday bars. None are on file. If none can be obtained, the test is reported as not runnable without look-ahead, and the line stays untested.
:::

<!-- rule:calculator -->

Use the [calculator](/ic-calculator/) for a strike check. Then override it where this table says so.

| The calculator does this | Do this instead |
| --- | --- |
| Target sigma is not the rule's distance | Set it to 3.00, or 3.25 after a gap down of 1% to 2%. 3.00 is the minimum. Never go lower. |
| Has no 3.00 row in its table | Read the desk line. It picks the further of the 0.030-delta strike and the sigma strike. Further is allowed. The backtests used the sigma strike. |
| Shows only a rounded strike | Take the rounded-down strike from the card's raw figure or the formula. If unsure, use the calculator's strike minus 1. |
| Shows "PUTS BLOCKED" at a gap of −1% or worse | Between −1% and −2%, ignore it and enter at 3.25σ. |
| Caps size at 50 contracts | Use it for the strike only. Size is the card number, sent as one order. |
| Minimum credit about $0.05 | Credit below $0.08 means skip. |
| Flags VXN only when it is up more than 2.00 | Up exactly 2.00 is already a skip. |
| Says "move the put to 3.25 sigma or skip" when VXN is up | VXN up 2.00 or more means skip. There is no 3.25σ option. |
| Default target sigma 2.90, and a 2.90 floor | 3.00 is the minimum. |
| Rounds strikes to the nearest dollar | Put strike down. Call strike up. |
| Exit box talks about QQQ touching the short put, and a Friday 1% band | The exit is the $1.50 stop on the spread's mark, plus the Thursday check at 15:45 ET (short strike × 1.01). |
| "Calls are off by rule" | The call buy (1.5σ) and the skip-week call sale (1.8σ) follow their own sections. |
| "STAND DOWN" when header IV is well under VXN, and an earnings-window note | Not rules here. Ignore them. |
| The Monday email can say "No FOMC" in a Fed week | Check the Fed's published calendar. |

<!-- rule:fed-put -->

A Fed week is any week that contains an FOMC decision day on the Fed's published calendar, as listed on the Monday card. An example is the week of Monday 7 December 2026, decision Wednesday 9 December, 14:00 ET (20:00 Brussels).

Trade the put spread as in any other week. Same Monday rules, same stop, same Thursday check. Wednesday of an FOMC week is a do-nothing day like any other Wednesday. The resting stop is the only exit.

No call buy in a Fed week. The call sale trades Fed weeks as normal, under its own skips.

<!-- rule:missed -->

If the entry day's approved trade was missed, skip the week and log it as a miss. This applies to the put spread, the call buy and the skip-week call sale. There is no later entry on any side, and no make-up trade.

"Missed" means the order was not filled by the cutoff. A Monday holiday is not a missed Monday. The week trades on Tuesday only. If Tuesday is missed, skip.

Log the contracts ordered, the contracts filled (including a partial fill) and the reason.

<!-- rule:holiday -->

On a Monday holiday the card is for Tuesday, the first trading day. Same rules, same Friday expiry, with DTE set to the days then left (3 for the call sale in a normal week). Nothing is placed later in the week.

Skip only if no weekly expiry is listed for the week's last trading day.

The put backtests include 61 traded Tuesday entries after Monday holidays. The call-sale backtest includes its 18 Monday-holiday Tuesdays.

:::caveat
The put backtests enter on Monday, and they also include those 61 Tuesday entries. They include 10 older Fed-week entries made at the Thursday open, with 0 stops in those 10. Fed Mondays were retested in all 135 Fed weeks: 81 trades, 0 stops. Thursday-open entries are not the rule. The rule is Tuesday after a Monday holiday, and no entry after that.
:::

<!-- rule:limits -->

One put spread a week. At most two trades a week in total: the put spread and one call-side trade. The call buy and the call sale never run in the same week.

An entry counts as one trade however many partial fills it takes, and however many same-day changes to the limit price. Contracts not filled by the cutoff are a miss, not a later trade.

These never count toward the two-trade limit: placing a stop, a stop fill, the Thursday check, the call sale's expiry-day close, an [[early-close]], and closing a stray position at the open. Any other order is a trade.

At most one put spread and one call spread open at once, and no shares. No rolling, re-selling, adding, or moving strikes. No QQQ shares as a hedge. That idea was tested and rejected.

<!-- rule:log -->

After the stop is on, log these quotes. Nothing is traded on them. The [[assistant|desk assistant]] may log them from the chain later in the day. Logging never delays an order.

- 10-wide put credits at 3.0σ, 3.5σ and 4.0σ.
- The ask and mid of 10-wide call spreads at 1.25σ, 1.5σ and 1.75σ, every Monday, bought or not. The log runs from 23 November 2026.
- When the call buy is a skip, also the 1.8σ call bid, ask and mid, and whether the sale is traded or sat out.

No price-based call-buy rule until about 30 Mondays are logged.
