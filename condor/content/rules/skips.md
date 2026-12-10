This table is the put spread. The call buy and the call sale have their own skips. Together with the pause rows, these are the only reasons to skip the put.

<!-- rule:skips -->

| Check | Result | Action |
| --- | --- | --- |
| Monday card | Missing | No new trade that week. Protective exits still apply. |
| Gap versus Friday's 16:00 ET close | Up, or gap down under 1% | Trade at 3.00σ. |
| Gap | Down 1% to 2% | Trade at 3.25σ. |
| Gap | Down 2% or more | Skip the week. |
| VXN, first reading versus last Monday's open | Up 2.00 points or more | Skip the week. No 3.25σ alternative. |
| Credit at the chosen strike | Mid below $0.08 | Skip the week. |
| Approved trade missed by the cutoff | Any side | Skip the week and log a miss. |
| Stops in the last 12 months, put and call-sale together | 2 | No new put spread and no new call sale on the next two Mondays. The call buy is not affected. |
| Overlay versus its own peak | 5.8% or more below | Pause new overlay trades until the loss is reviewed. |
| A single overlay week | Loss of 4.1% of the account or more | Pause new overlay trades until the loss is reviewed. |
| Early close | Any | Ends all QQQ trading that week. Logged with a reason. It does not by itself start the two-stop pause. |

The only VXN skip for the put is a rise of 2.00 points or more versus last Monday's opening reading. CPI weeks and company-earnings weeks are not put skips.

<!-- rule:stop-count -->

Each stop fill counts as one toward the two-stop pause. A put stop and a call-sale stop in the same week count as two and start the pause that week. A stop in week W blocks new put spreads and new call sales in weeks W+1 and W+2.

An early close is not a stop and does not count. The Thursday check and the call sale's expiry-day close do not count. A third stop inside the same rolling 12 months starts another two-Monday pause.

At each stop, log the stop count at that time (rolling 12 months) and the Monday the pause ends.

The pause ends by itself. It does not need a "resume". The regime review is a note: it neither extends the pause nor ends it. When the pause ends, restart at the number the Monday card gives, which is the smaller of the size rule and the cash fit.

The call buy is not affected by this pause. The loss-limit pauses do stop the call sale as well as the put. They are a different switch.

:::caveat
The two-stop pause stops new put spreads and new call sales. The call buy keeps trading. The loss-limit pauses stop the put spread and the call sale in the same way, and they do not lift themselves.
:::
