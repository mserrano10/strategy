The call side is evidence, not a second income engine. The buy and the sale never run in the same week. The sale exists only for the weeks the buy is a skip.

<!-- rule:call-buy -->

Every entry day, after the first VXN reading and by the cutoff, buy 20 contracts of a 10-wide QQQ call spread at 1.5σ above the price. The most it can lose is the debit paid.

The long strike is `S × exp(0.5σ² + 1.5σ)`, rounded up to the next whole dollar, with σ and S as in the strike formula. Sell the call $10 higher.

Skip the trial that week if any of these apply:

- QQQ gapped up 1% or more at the open.
- VXN is below its median of the past 52 weeks.
- QQQ is above both its 20-day and 50-day moving averages.
- It is the second week of a bounce.
- It is a [[no-call-buy|no-call-buy week]]: a Fed week, a named election week, or a week with a hard geopolitical deadline named on the card before the week starts. If it is not on the card, it is not one. Only the call buy is skipped. The put spread and the call sale trade as normal.

In most weeks the trial is off. When it is off, the call sale may trade instead.

The order is a limit at the ask or lower. No order before the first VXN reading is on the card. At the cutoff, cancel any unfilled order and skip the week. A fill after the cutoff is a rule break, logged and reported the same day.

If the approved call buy was missed, skip the week and log a miss. There is no later entry.

Each extra $0.10 a spread costs about $200 a trade at 20 contracts. Breakeven over 2010–2026, with every skip applied, was an average payout of about $0.93 a spread.

How the skips depend on the price paid, using the median Monday price of the 1.5σ 10-wide spread:

| Median price paid | What it means |
| --- | --- |
| Below about $0.17 | Buying every week would have beaten the skip rules. |
| $0.17 to $0.33 | The low-VXN skip and the above-both-averages skip cost money. |
| Above about $0.33 | All four skips pay. |

The median since 2018 is $0.145 on real-price estimates and $0.37 on model prices. One real fill implied about $0.35, and it was taken mid-week in a selloff, which is not how the rule enters.

The skip filter was tested out of sample on 2018–2026. It beat randomly chosen skips, but with QQQ's long-run rise removed the result (p = 0.006) misses the bar used here (p below 0.003). The top three weeks made 43% of the profit since 2018. At 200 contracts the model drawdown since 2010 breaks the survival rule, which is why the trial stays at 20.

:::caveat
Only about one real fill so far. The Fed-week skip, the $0.35 ceiling and the 20-contract size each have their own status below. A price-based rule is not in force.
:::

<!-- rule:fed-call -->

The Fed-week skip on the call buy stays as originally written.

A pre-registered test of dropping it failed. The 15 Fed weeks in 2010–2017 where the buy would have fired paid nothing (a loss of about $6,300 at 20 contracts on the hypothetical book). The 2018–2026 gain of about $33,200 came from two relief-rally weeks, 18 March 2022 and 3 November 2023. Without them the hold-out was a loss of about $6,000. The data cannot tell keeping the skip from dropping it, so the skip stays.

The stake is small: a Fed-week buy risks about 0.07% of the account at the $0.20 debit used in that note.

Retest: a paper log of the 1.5σ call-spread quote in every Fed week, scored after 24 Fed weeks (about the end of 2029), plus a 2001–09 synthetic run. Progress is checked at the 15 May 2027 review.

<!-- rule:call-cap -->

The limit is the ask or lower, and never above $0.35 a spread. If the ask is above $0.35, skip the week and log the ask.

The $0.35 maximum is an interim ceiling, not a tuned number. It is replaced by a pre-registered test once about 30 Mondays of logged prices exist.

The basis for the interim number: the one real fill implied about $0.35, and at a $0.35 debit the backtest still made about +$198,000 (20 contracts, 2010–2026), positive in 12 of 17 years, with a worst three-year loss of 1.8% of the account.

<!-- rule:call-price -->

A price-based call-buy rule is deferred until about 30 Mondays of ask and mid are logged, at 1.25σ, 1.5σ and 1.75σ, bought or not. The log starts 23 November 2026.

Until then the skip rules stay as written. The interim ceiling stays at $0.35.

<!-- rule:call-size -->

The trial is 20 contracts. Not 50, not 200.

The survival line is 6% of the account for the worst drawdown and for the worst 156-week loss, at a $0.35 debit and at the highest logged ask. It was raised from 3.5% after that line failed: the structural worst is 5.55%, and the bootstrap estimate is 5.93% to 6.05%. The 6% line was not chosen by a test. On the 20,000-path run the worst drawdown estimate is 5.9% and the worst 156-week loss is 5.6%. Across seeds the drawdown estimate is about 6.0% to 6.1%, and six of ten seeds are above 6%. That is on the line, not a pass. There is no room to add contracts. The single-trade loss, the debit, is about 0.12% at 20 lots.

Do not raise the $0.35 ceiling above about $0.37 without re-scoring. The structural estimate reaches 6% near a $0.38 debit, and fees add about 0.2 points.

<!-- rule:call-sale -->

This is a trial to collect evidence, not an income rule. Sell a 10-wide call spread at 1.8σ only when the call buy is skipped under its skip list. A price skip is not that list: if the ask is above $0.35, or an order was placed and not filled, there is no call sale that week.

Sell only if all of these hold. Otherwise skip.

- The call buy is skipped under its skip list. A price skip, ask above $0.35, or an unfilled order, is not a skip week: no call sale.
- No two-stop pause is in force.
- The prior week was not down more than 1%, measured from that week's Monday open to its Friday close. That is not the lottery's Friday-to-Friday window.
- Opening VXN on the entry day is 20 or higher. Below 20, sit out. There is no fill evidence there.
- The mid is $0.08 or higher. Never move the strike closer to reach it.

Strike: `S × exp(0.5σ² + 1.8σ)`, using the same sigma as the put, with S the open of the first trading day. Round up to the next whole dollar. Buy the call $10 higher. Further out is allowed. Closer is never allowed. On a Monday holiday, DTE is 3 in a normal week.

Size: 20 contracts. If opening VXN is above 30, 10 contracts, because credits there are beyond the fill data. A full 20-contract wing is about 3.3% of the account.

Order: no order before the first VXN reading is on the card. One limit at the mid, never lowered below $0.08. The same cutoff as the put. A missed entry is a miss, with no later entry and no make-up trade. If no weekly expiry is listed for the week's last trading day, skip.

Fed weeks: the call sale trades as normal. Its other rules still apply.

Exit: the same $1.50 stop-market, on the mark, good till cancelled, attached to the entry, never moved. No Thursday check. On expiry day at 15:45 ET (21:45 Brussels in a normal week), if QQQ is at or above the short call strike or within $1 below it, close the whole spread with one ticket that also cancels the stop. Otherwise do nothing, and let it expire. The expiry-day close is mechanical. It does not count toward the two-trade limit. It exists so that no short call near the money is carried into the final minutes.

The Monday sale entry counts as the call-side trade. Log the 1.8σ bid, ask and mid every week the call buy is a skip, whether the sale is traded or sat out.

Review after 26 traded weeks, or the first loss bigger than about 1.0% of the account, whichever comes first. The source wrote that loss trigger as a dollar amount at the account then in use. 1.0% is that amount as a share of the account.

On the 2010 to 20 November 2026 backtest, 20 contracts and 10 when VXN is above 30, fees included, credits in line with typical fills, the $1.50 stop, mids under $0.08 skipped, and the expiry-day close included: 189 weeks, 4 stops (2 of them closed through the strike on Friday, 1 a gap fill), about +$509 a year. The 2010–2017 half was about +$517 a year and 2018–2026 about +$503. The expiry-day close would have fired 5 times and costs about $20 a year. The worst week was about 0.9% of the account (3 February 2023, a gap through the stop). The worst year was 2023. The expected value is small and not distinguishable from zero.

Why only skip weeks: the call buy already takes the rebound-prone weeks. This sale runs only when that buy is off.

:::caveat
This is a trial to collect evidence, not a source of income. The expected value is small and not distinguishable from zero. Review after 26 traded weeks or the first loss bigger than about 1.0% of the account, whichever comes first.
:::

<!-- rule:lottery -->

Suspended since 23 November 2026. Not traded.

What it was: after a week in which QQQ fell 2% or more, buy a 10-wide call debit spread about 1.56σ above the price, 220 contracts, paid from the pot, and hold it to Friday. The prior week for this old rule was Friday's close to the previous Friday's close, not the call sale's Monday-open to Friday-close window.

It was suspended because, on the same 2010–2026 weeks, at the same 20-contract size and a $0.20 debit, the call-buy trial did better on every measure used: total, average year, worst drawdown and longest losing streak. The two bets would have fired in the same week often enough that they are not independent. At 220 contracts the lottery deepened the account's worst drawdown.

The pot is still fed, at 25% of the monthly put-credit split, and it pays for no bets. It would pay for lottery bets only if this rulebook is changed to bring the lottery back.

The old rule, the year-by-year record, and the comparison are kept as evidence, not as instructions.
