<!-- block:frame -->

## What it is

Most of the account is SPY. Each Monday the overlay sells one QQQ put spread, $10 wide, about 3σ below the open, and lets it expire on Friday. The credit is small. The long put caps the loss.

A call buy of 20 contracts at 1.5σ runs only in weak weeks. A call sale runs only when that buy is skipped for a listed reason. An ask above $0.35 is not that kind of skip: there is no call sale that week. The lottery is suspended. At most two new trades a week.

## What can go wrong

At 3σ the left tail is fatter than the bell curve: 7 of 883 weeks closed below the line (0.8%), about five times the model. A normal stop is about 2.7% of the account. The worst modelled week was 4.8%. A full wing is 17.26%. The backtest has not held a put through a 2008-style week, because the skips were already out.

The edge is not proven. It is judged on live fills through 15 May 2027.

## How a rule is decided

Every rule has one label. **Decided by test:** the pass line was hashed before the run. **Up for testing:** the test is written and has not run. **Untested:** no test is written yet; a decision is due within 30 days of the label. **Kept on worst case:** a test could not separate the options, so the smaller loss stays. **Tested, not pre-registered:** the data exist, but no pass line was written first.

<!-- block:rhythm -->

| When | What happens |
| --- | --- |
| Monday, after 09:30 ET | Read the gap and the first VXN print. Sell the put. Place the $1.50 stop. Then the call side, or nothing. |
| Tuesday and Wednesday | Nothing. Do not look at the option price. |
| Thursday, 15:45 ET | Close the put only if QQQ is at or below the short strike × 1.01. |
| Friday | The put expires if it is still open. The call sale has its own 15:45 ET check. |

A Monday holiday trades on Tuesday. A missed entry is a skip. There is no later entry. The full times, the strike formula and the [calculator traps](/condor/rules/#calculator) are on the rules page.
