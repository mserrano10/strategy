Tuesday, Wednesday, and Thursday before the check: there is nothing to do. Do not look at the option price or the P&L. If the stop fills, the week is done. If it does not, the week is done too. If there is an urge to act, the early-close rule is the only door, and an urge is not a reason.

<!-- rule:stop -->

Right after entry, place a buy-to-close stop on the whole spread at $1.50.

- Stop-market, not stop-limit. A limit can leave a gap week unfilled.
- Triggered on the [[mark]].
- Good till cancelled. A day order dies at Monday's close.
- Attach it to the entry as a first-triggers order, so there is no window between the fill and the stop.
- Never widen it, move it, or manage it by hand. It is cancelled only by the one-ticket closes in this section: the Thursday check, the expiry-day close on the call sale, and an early close.
- A cancelled or missing stop is a rule break, logged and reported to the accountability contact the same day.
- When it fires, the trade is done. No repairs, rolls, re-sells or adds. A stop fill ends put trading for the week. No new put spread until next Monday.

The call sale uses the same $1.50 stop, placed and left the same way. It does not use the Thursday check. It adds an expiry-day close, in the call-sale rule.

Protective exits sit outside the weekly trade limit. The stop and the expiry-day close never depend on the card. The Thursday level is printed on the card. If the card is missing, use the short strike × 1.01. Never exit on feel. The only discretionary exit is the early close.

<!-- rule:thursday -->

On the card, the Thursday level is the short strike × 1.01.

At 15:45 ET (21:45 Brussels in a normal week) on the second-to-last trading day, compare QQQ's price with that level.

- If QQQ is at or below it, close the whole spread with one ticket that also cancels the stop.
- If QQQ is above it, do nothing. Do not look at the option price. Do not touch the stop.

That day is Thursday, or Wednesday in a Thursday-expiry week and in Thanksgiving week. The check takes under two minutes. Do nothing else.

Otherwise hold to Friday and let the spread expire.

The call sale has no Thursday check.

<!-- rule:early -->

An early close, before the Thursday check, is the only discretionary exit.

Close the whole spread with one ticket that also cancels the stop. Never close part of it. The close ends all QQQ trading for the rest of the week. Write the reason in the log the same day and tell the [[assistant|desk assistant]].

More than two early closes in a quarter is reported like a rule breach. Trading is not paused for the report.

An urge to exit is not a reason. Write the urge in the log and do nothing until the next scheduled check.

An early close does not count as a stop, and it does not by itself start a pause. The two-stop row is the only pause a stop can start.

<!-- rule:gapfill -->

If the stop fills far past $1.50, including a gap fill at the open, accept the fill and log it.

The next trade is unchanged. No stop-limit orders. The week after is not skipped for that reason.

In the current backtests, 1 of the 7 put stops was a gap fill, on 6 December 2018, at about $2.8 in the model. One of the 4 call-sale stops was a gap fill, on 3 February 2023, about 0.9% of the account at 20 contracts. The model also puts a stop-day fill of up to $3 in the stress runs. Gap fills are rare. Size for them.

The 5.8% and 4.1% loss limits still apply if the fill is large enough to reach them.

<!-- rule:stray -->

If any position or any shares appear in the account on Monday that are not on the card, close them at the 15:30 open with one ticket and tell the desk assistant.

This is not a new trade and does not count toward the two-trade limit.

<!-- rule:broker -->

Confirm that the broker accepts a resting mark stop on a vertical spread, both the put spread and the call sale. A paper order or one contract is enough. Keep a screenshot of the working order, and write down the fallback if it does not.

:::caveat
This check is the test, together with a log of every stop fill. Wide quotes at the open on far out-of-the-money spreads with one to five days left can push the mark to the trigger with no real move in QQQ. Fallback, only if this check fails, and only if the fallback was decided before entry: a conditional close at the QQQ level that matches a $1.50 mark, plus an alert. It replaces the resting stop. It never runs beside it. It is never used by choice.
:::

<!-- rule:conduct -->

Trade only from the Monday card. Any trade that is not on the card is a rule break: do not place it, and tell the desk assistant the same day what was wanted and why. Only a written change to this rulebook, made outside market hours, can add a trade. The assistant cannot approve one.

After a stop fill, a Thursday close, or an early close, there is no new QQQ position of any kind until the next Monday card. Any plan to rebuild the SPY core is written outside market hours, in equal pieces, on dates fixed in advance, and may only be stricter than these rules.

These rules cover every QQQ trade, shares included.

Trades are counted per order. Protective exits do not count toward the two-trade limit. Placing a stop does not count either.

The desk assistant checks three times each weekday that the position matches the card and that the stop is still working. There is no need to look at prices. A missing or cancelled stop is reported the same day. Broker fill alerts arrive the same day. Broker confirmations arrive the next day.

A rule breach, or more than two early closes in a quarter, is reported the same day. Trading is not paused for it. The report is not optional.

The large past losses came from repairs, mid-week trades and revenge trades, not from following the rules. The rules already forbid each of those moves: Monday (or holiday-Tuesday) entry only, never closer than the card's strike, never move a strike in, never roll, always take the $1.50 stop. A rule break gets a firm flag. No extra pause is added for it.
