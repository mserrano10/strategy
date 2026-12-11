Size is the control. The other knobs do not scale the loss down. Limits that depend on the account are stated as a share of the account. Option prices ($1.50, $0.08, $0.35) stay in dollars. They are not account-size figures.

<!-- rule:size -->

The written size is 105 put contracts when no call sale is open. The 17.5% cap covers the put wing and the call-sale stop together, and the put size gives way.

The card prints the smallest of 105, the loss cap in put contracts, and cash on hand ÷ $1,000, each rounded down. The loss cap is (account value at the 15:30 open × 17.5% − the call-sale stop) ÷ $1,000. The call-sale stop is about 0.5% of the account at 20 contracts and about 0.3% at 10, and zero when no call sale is on.

At the account this rule was scaled to, that is 105 put contracts with no call sale, 102 when a 20-contract call sale has filled, and 104 when a 10-contract call sale has filled. After credit those three cases are 17.26%, 17.28% and 17.35%. Gross they are 17.36% to 17.45%. Percentages in this rulebook are after credit unless marked gross.

Never send more than the card. More than the card is a rule break, reported the same day. The sleep test can only lower the size. One order for the whole size. Do not split it.

With no call sale, 105 contracts is the largest size that fits the cap (17.36% gross, 17.26% after credit). The card falls below 105 if the account falls below the level where one wing is 17.5%. If the put is sent at 105 and a call sale fills afterwards, the combined case is about 17.8%, which is above the cap. That timing gap is the open caveat on the card.

The worst combined case is a call-sale stop earlier in the week followed by a full put wing: about 17.8% of the account, above the 17.5% cap. Going bigger scales that case up. At 121 contracts a full wing is 19.9%. 121 is not a starting size. Do not scale to 200 contracts on this evidence: a typical stop would be about 5% of the account.

For reference, a full wing after credit is 9.9% at 60 contracts, 15.0% at 91, 17.2% at 105 and 19.9% at 121.

:::caveat
105 contracts is the chosen size and is above the size recommended to start (91). The research condition for 105 was a clean stretch and one real fast-market stop fill. Neither has happened yet. One full wing with no stop fill is 17.2% of the account after credit, 17.4% gross. Two bad weeks in a row is about 32% if the second week is re-sized by the cap, and about 34.5% if it is not. A typical stop is about 2.7% at the backtest fill of about $1.60, about 3.5% at a flat $2.10 central fill, and about 5.1% at a flat $3.00 stress fill. The $2.10 and $3.00 figures are models, not live fills. Credits in the model are about $0.02–0.03 too rich at VXN 20–25. The old 2000–09 stand-in lost money. The 17.5% cap is not a researched level: it is the 105-contract wing as a share of the account, rounded up. It is up for testing with the neighbouring caps.
:::

<!-- rule:cap -->

A full loss on one spread, one wing, must be no more than 17.5% of the current account. Recheck it every Monday at the 15:30 open.

The stop level does not change the size. The cap is the wing, not the stop.

When size was reset from 60 contracts to 105, the old 10% cap became 17.5%, in proportion. The cash reserve, the below-peak pause and the weekly pause were reset with it. The weekly pause sits a little above a strict proportional scaling. That is stated with the pause rule.

<!-- rule:sleep -->

Before entering, write down the loss at the stop and the loss if a gap jumps the stop. Stay under the smaller of the loss you would sleep with and the cap.

The sleep test can only lower the card size. It cannot raise it.

<!-- rule:cash -->

The reserve is one full put wing: 17.2% of the account after credit, 17.4% gross, at 105 contracts.

The call sale's full wing at 20 contracts is about 3.3% of the account. The broker margins only the larger wing when a put spread and a call spread are open together, so the put-wing reserve covers both sides. That margin treatment is confirmed. The worst realised combined loss, a call-sale stop earlier in the week and then a full put wing, is about 17.8% of the account. That is a loss figure, not a margin requirement.

In a V-shaped week both stops can hit: a normal put stop (about 2.7%) plus a call-sale stop is about 3.2% of the account. With the put stop at a flat $2.10 central fill the same pair is about 4.0%, just under the 4.1% weekly pause. These two combined shares were not printed as percentages in the source. They are the source's dollar estimates divided by the account it used.

A call buy can lose at most the debit that was paid for it.

:::caveat
The broker-margin point is a loss figure of about 17.8%, not a statement that the margin requirement exceeds one wing. The reserve is still one put wing.
:::

<!-- rule:split -->

While the lottery is suspended, put credit is split as a fixed amount each month: 50% to the SPY core, 25% to [[tqqq|TQQQ]] and 25% to the [[pot]]. No timing calls.

If this rulebook is changed to bring the lottery back, the pot is again fed only by put credit, and the split in this paragraph stops.

<!-- rule:pause-loss -->

New overlay trades, the put spread and the call sale, pause until review in either of two cases:

- The overlay is 5.8% or more below its own peak.
- A single overlay week loses 4.1% of the account or more.

The pause ends when the account owner writes "resume" to the [[assistant|desk assistant]] after the review. The assistant cannot end it.

The worst overlay drop in the 2010–2026 backtest, scaled to 105 contracts, was the December 2018 week, about 4.8%. The 5.8% line never fired in that period. It would have fired in the 2000–09 stress test. A week of 4.1% or more happened once in 2010–2026, that same December 2018 week.

The 5.8% line is the old 60-contract below-peak pause, scaled in proportion to 105 contracts. Scale it again if size changes. The 4.1% weekly line sits a little above the proportional scaling of the old weekly pause.

After any pause, restart at the Monday card's number.

:::caveat
The 4.1% weekly line is not a researched level. It is up for testing with the loss cap. Neighbouring pause lines are compared at the 15 May 2027 review. One typical put stop at a flat $2.10 fill (about 3.5%) sits under it, and so does a typical put stop plus a call-sale stop in the same week (about 4.0%). The December 2018 week (about 4.8%) and a $3.00 stress stop (about 5.1%) are above it and would pause trading until review. Two typical $2.10 stops together are about 7.0% of the account, over the 5.8% below-peak line, so two stops in quick succession would pause trading until review as well. The 4.0% and 7.0% shares are the source's dollar estimates divided by the account it used.
:::

<!-- rule:rebuild -->

After any overlay loss, do not sell SPY to refill the reserve.

Size the next trade so its full wing fits the cash still on hand, and still stays under the 17.5% cap. All overlay credit goes to cash until the one-wing reserve is back. Then return to 105 contracts, if the cap and the cash still allow it, and return to the 50/25/25 split.

The same restart applies after a two-stop pause: the card's number, which is the smaller of the size rule and the cash fit.
