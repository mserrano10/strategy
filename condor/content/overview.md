<!-- block:frame -->

## What it is

Most of the account is held in SPY. On top of that sits a small [[overlay]]: once a week, sell one QQQ [[put-spread|put spread]], $10 wide, about 3[[sigma|σ]] below Monday's open, and let it expire on Friday. The lower put caps the loss. The payment received up front is the [[credit]]. If QQQ stays above the sold strike, both puts expire and the credit is kept.

Distance is read from [[vxn|VXN]], not from the implied volatility at the top of the option chain. One sigma is one standard deviation of the move from Monday's open to Friday's close:

```formula
σ = VXN ÷ 100 × 1.03 × √(calendar days to expiry ÷ 365)
```

On a normal Monday that is 4 days. At VXN 30, 1σ is about 3.2% of the price, about $21 if QQQ is at 650. A typical week moves about 0.8σ. Three sigma is a long way out, and the credit is small on purpose.

Two call trials sit beside the put, and never in the same week. A [[call-debit|call buy]] of 20 contracts, 10 wide, at 1.5σ, is on only in weak weeks, so most weeks it is off. A [[call-credit|call sale]] of 20 contracts (10 if opening VXN is above 30), 10 wide, at 1.8σ, runs only in weeks the call buy is a skip. The [[lottery]] is suspended. At most two trades are opened in a week: the put spread and one call-side trade.

Cash is held for one full put [[wing]]. Only one side can finish in the money in a week, so that reserve also covers the call sale. Everything else stays in SPY, apart from a fixed monthly split of put credit. The role of the overlay is modest cash income on top of the SPY core, run as a risk process. It is not a second portfolio.

## Why it can work

Most weeks do not fall three standard deviations. Selling that far-away insurance collects a small credit in ordinary weeks and gives it back, through the stop or the wing, in the weeks that are not ordinary. The design bet is that the credits, after the stops, are a small positive, and that size is kept where a normal stop is about 2.7% of the account rather than a wound.

The whole account is judged against [[spy|SPY total return]]. The overlay is judged on cash income, not on whether it beat SPY. In the model, since 2010, that income is modest: on the order of 2.5–3.2% of the account a year at the written size, before the bear-case prices that take it to about zero or below. The edge is not proven. It is judged on live fills through the review on 15 May 2027.

The skips and the stop are there because the formula's bell curve is too thin in the left tail. They are not a claim that the tail has been removed.

## What can go wrong

Real QQQ weeks have a fatter downside than the lognormal formula. From 2010 to 2026, QQQ closed below the 3σ line in 7 of 883 weeks (0.8%) and traded through it in 10 (1.1%), about four to five times what the bell curve gives (0.15% and 0.27%). Up to about 2σ, Friday closes fit the curve. Intraweek touches already run about 1.4 times the model at 1.8σ. Five of the seven closes were in weeks the gap rule or the VXN rule already sits out. The other two, and the ordinary stop weeks that are not tail weeks, are why the stop and the size cap exist.

A normal stop is about 2.7% of the account at 105 contracts. A gap can fill the stop far past $1.50. The worst modelled week, the Thursday 6 December 2018 gap, was about 4.8%. A full wing is 17.2% of the account after credit. It has not happened in the backtest since 2010 with the stop in place. Without the stop, the week of 21 August 2015 would have been one. The backtest has also never held a put spread through a 2008-style or COVID-style week: the skips were already out. The 17.5% cap is the insurance for the week the book has not held.

Model option prices are not quotes. Stops in the model can fire later than they would on a real screen. The backtest uses daily bars, so the path inside the day is approximate. Tax is not modelled, and no rule relies on it.

The losses that have actually been large came from breaking the rules: a closer strike, a larger size, a repair, a roll, a mid-week entry. The rules forbid each of those. There is no separate repair book.

## How a rule is decided

Every rule is in one of three states.

- **Decided by test.** The method and the pass line were written down before the test was run, and the result is what the rule now says.
- **Up for testing.** The rule is in force as written, and the test that can change it is already written down. The badge names that test.
- **Decided by default.** A test could not tell two versions apart, or no such test has been run. The rule stays as it was originally written, and it carries a retest date where this revision sets one.

There is no fourth state. If a pre-registered test cannot separate two options, the original wording stays, the label is "decided by default", and a date is set to look again. Labels and retest dates in this revision apply once that way of deciding has been cleared by an independent review. Until then the way of deciding is itself only proposed.

:::caveat
This default rule is proposed. It is not in force until an independent review has cleared it. The "decided by default" labels apply only once it is.
:::

<!-- block:rhythm -->

Three touches in a normal week. Times in the table are Brussels. In a [[clock-gap|clock-gap week]] every Brussels time is one hour earlier. The Eastern times do not move.

| When | What happens |
| --- | --- |
| Monday, about 10:00 | The [[card|Monday card]] arrives with provisional readings. No card, no new trade. |
| Monday, 15:30 (09:30 ET) | Regular open. The gap is QQQ's official open against Friday's official 16:00 ET close. |
| Monday, about 15:45 (09:45 ET) | First VXN reading. Compare it with last Monday's opening reading. Then enter, then place the stop. |
| Tuesday and Wednesday | Nothing. Do not look at the option price. If the stop fills, the week is done. If it does not, the week is also done. |
| Thursday, 15:45 ET (21:45 Brussels) | Put spread only: if QQQ is at or below the short strike × 1.01, close the whole spread with one ticket that also cancels the stop. Otherwise do nothing. |
| Friday | The put spread expires if it is still open. The call sale, if it is on, has its own 15:45 ET check. |

A Monday holiday is not a missed Monday. The week trades on Tuesday, with the same Friday expiry, and nothing is placed later than that. The cutoff on the entry day is 17:00 Brussels (11:00 ET), or 16:00 Brussels in a clock-gap week.

<!-- block:expect -->

Most weeks, a small credit is kept.

Now and then the stop hits. At 105 contracts a normal stop is about 2.7% of the account. A flat $2.10 fill, which is a model and not a live fill, is about 3.5%. A flat $3.00 stress fill is about 5.1%.

Rarely, a gap jumps the stop. The December 2018 week was about 4.8%, roughly a quarter of the way into the wing. A full wing is 17.2% after credit. The backtest since 2010, on model credits, has no full loss with the stop in place. The backtest is not a ceiling.

A rule breach, or more than two [[early-close|early closes]] in a quarter, is reported by the [[assistant|desk assistant]] the same day. Trading is not paused for the report. The report is not optional.

> A long string of impressive numbers multiplied by zero always equals zero.

Three principles sit under the rules. Slow and steady: do not overreach for return or overtrade for income. The only real control is size. Everything else has black-swan fragility. Two trades a week, and no revenge.
