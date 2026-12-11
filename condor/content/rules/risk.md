Read this next to the size rules. The percentages are shares of the account at the written size of 105 put contracts, unless a row says otherwise. Dollar losses that only restated those shares are not repeated.

<!-- rule:risk -->

| What | Overlay | Whole account | Basis |
| --- | --- | --- | --- |
| Normal bad week, a $1.50 stop | About 2.7% at the backtest fill. About 3.5% at a flat $2.10 fill. | — | Backtest, 2010–2026. |
| Worst week | 4.8% (6 December 2018, a gap through the stop). | 13.1% (20 March 2020). The put spread was skipped that week. | Overlay: backtest. Account: actual. |
| Worst combined week | 17.28% or 17.35% if the call sale filled first (102 or 104 puts). 17.77% or 17.51% if it fills after the put is in at 105. | — | Model arithmetic. The late case was accepted. |
| Stress week, never observed 2000–2026 | One full wing, 17.2%. | About 29% to 32%. | Model estimate, unverified. The account range is the source's own figure. |
| Worst 12 months | +2.1%. −16.1% if the resting stop fails. | −15.3%, against SPY total return of −18.6%. | Overlay: backtest 2010–25, model credit. Account: an older overlay from 2018, cash in T-bills, not the current rules. |
| Worst drawdown, 2000–09 | The risk summary states −8% to −13%, with no full wings. The later stand-in check, put side alone with the stop, states −5% to −8%. | — | Rough stress test. QQQ weekly options began in June 2010. Both ranges are in the source. They are not the same run. |
| Call sale, worst week | About 0.9% (3 February 2023, a gap through the stop). A full wing is about 3.3%. | — | Backtest estimate, 1.8σ trial, 20 contracts. |
| Overlay pause | 5.8% below the overlay's own peak, or a single week of 4.1% or more. | — | Scaled to 105 contracts. The 5.8% line never fired in 2010–2026 (the worst drop was about 4.8%, December 2018). A 4.1% week happened once. The 5.8% line would have fired in the 2000–09 stress test. |

A bad week for the overlay usually costs about 2.7%. The designed worst case is one full wing, 17.2%. That has not happened since 2010 with the stop in place. Without the stop, the week of 21 August 2015 would have been a full wing. The stop held it to a normal stop, about 2.7% at the written size.

The account's worst weeks come from SPY, not from the overlay. From 2018 on, SPY sets the worst drawdown.

:::caveat
2010–2026 contains real sell-offs: the COVID crash (QQQ −28.6% from 19 February to 16 March 2020) and the 2022 bear market (−35.1%, December 2021 to November 2022). It contains nothing as deep or as long as 2000–02 (−83%) or 2007–08 (−53%). In the COVID weeks the put spread was not in the market. The gap skip kept it out of the three worst weeks. The VXN skip kept it out of the other two. The backtest has never held a put spread through a COVID-style or 2008-style week. The worst weeks it did hold were August 2015 and December 2018 (about 4.8%). The 17.5% cap is the insurance for the week it has not held. The account's −15.3% worst 12 months is from an older overlay that included an every-week call sale. It is not the current rules.
:::

Backtest option prices come from a model, not real quotes. Model puts come out too cheap, so real stops can fire earlier. The backtests use daily prices, so stop timing is approximate. Tax is not modelled. No rule relies on it.
