## Method

A review of the live book asked where the large losses came from, and whether any of them is one of the model's seven stops. This page keeps the finding and the rule that follows from it. It does not list the dates, the contract counts, or the dollar results of those live trades.

<!-- prereg -->

## Results

The large live losses came from breaking the rules: an entry that was not the entry day, a strike closer than 3σ, a size above the rule, a credit below $0.08, a repair or a roll, or not buying back at $1.50. None of those losses is in the model's list of seven stops.

The rules already cover each of those moves. Monday entry only, or Tuesday when Monday is a holiday. Never closer than the card's strike. Never move a strike in. Never roll. Always take the $1.50 stop. A rule break is flagged the same day. No extra pause is added.

The model does not see the path inside the day, and it does not see a real fill in a fast tape. Far-out skew in the research chain came from one pre-market snapshot. The $0.08 filter in the backtest runs on model credit, not the live quote, so it drops some weeks that were real losses and it flattered some stop-level comparisons. Any pattern found in seven stops over seventeen years is a hint, not proof.

## What this can mean

The rulebook's job is to make the discretionary moves unavailable, not to add another pause after they have already happened. Conduct is decided by default because it is the control, not because a test found an optimal number of allowed repairs. The allowed number is zero.
