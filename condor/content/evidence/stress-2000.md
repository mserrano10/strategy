## Method

Reviewed 16 November 2026. The old 2000–09 stress used VIX times 1.066 as a stand-in for Nasdaq volatility. Real Nasdaq volatility was about 2.1 times that in 2001 and about 1.35 to 1.6 times in 2002–2006, so the strikes sat too close. QQQ weeklies did not exist until June 2010. The rerun is a rough stress test, not tradable history. Findings only. The rules were not changed.

<!-- prereg -->

## Results

The old run showed 11 full wings. With real volatility, held to expiry and no stop, the count is 2: 14 April 2000, QQQ −25.3%, and 2 March 2007, −6.6%. With the $1.50 stop the count is 0. The 14 April 2000 week rests on back-filled volatility. There is no VXN before 23 January 2001.

A first fix made the decade look like a small profit, and the model's skew priced credit at zero at high volatility, so most 2000–2002 weeks simply did not trade. That is not a real filter.

Put side alone, today's book, a flat $0.08 credit and the stop: about +0.1% to +0.8% a year on the 60-contract test, worst week about 1.6%, maximum drawdown about 5% to 8%, no full wings. The evidence summary scales the dollar result by 1.75 at the written size and states about the same small profit in dollars before that scaling is read as a share of the account. This page keeps the source's own +0.1% to +0.8%. The old condor that also sold calls was about −0.1% to +0.4% a year, drawdown about 5% to 9%.

The risk summary's wider range, −8% to −13%, is an earlier statement of this decade. Both ranges are in the source. They are not the same run. The later, corrected stand-in is the −5% to −8% drawdown.

2000 alone still loses. The 60-contract figure is about $25,000 to $54,000. At the written size the same range is about 7% to 16% of the account, the source's scaled dollars divided by the account it used. Do not scale to 200 contracts on this evidence. A gap-floor week at that size is about a third of the account.

Stand-ins that were checked, and what became of them:

| Stand-in | What turned up |
| --- | --- |
| Engine skew, 0.541 and 0.696 times VXN | Prices a 3.0σ credit at zero once VXN is 50 or higher, so most 2000–02 weeks did not trade. Not a real filter. |
| Model near-strike prices from VXN | A 0.8× test that seemed to make the stop beat holding was one-sided and rests on one week. It came from one calm-day snapshot. Stress reverses it. |
| Model credit, and the $0.08 floor on model credit | About $0.02 to $0.03 too rich at VXN 20–25 on real fills. No data under VXN 20. |
| Pre-2001 VXN backfill, VIX times about 2.2 to 2.4 | Cannot be checked. |
| Yahoo VXN, 2001–03 | 9% to 15% above the FRED series. |
| A simulated triple-QQQ path | About 1.9 points a year too high. It flips nothing. |
| A covered-call model that had been tried | Already discarded. |
| Tail-hedge skew | Not in the rules. |

## What this can mean

Check every stand-in against real data before it counts, whichever way it pushes. The corrected decade is a small profit with no full wings, and it is not a ceiling and not a permission to size up. 2000 alone is a loss. The cap is the insurance for the week this sample has not held.
