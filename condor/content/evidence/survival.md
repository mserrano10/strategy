## Method

Two survival checks. Both assume the next worst stretch is worse than the worst already seen.

v1 multiplied the historical worst by 4.92, the largest ratio of a new record to the record it replaced. A line passed only if that product sat inside its limit. It was hashed before the run. It ran as written and failed every line.

v2 was written after that failure, and it says so. Each line is the worst of three estimates, never the average. E1 is the observed worst times 1.5. E2 is the 99th percentile of a block bootstrap, 13-week and 52-week blocks, 20,000 paths, seed 20261210, taking the worse block length. E3 is the largest loss the written rules allow. The engine's 2000–09 volatility proxy is excluded. The numbers below are from v2_results.json.

<!-- prereg -->

## Results

v1, for the record. The cap: 17.26% × 4.92 = 84.6%. The call-buy worst drawdown: 2.1% × 4.92 = 10.2%, against a 3.5% line. The method is defective. The 4.92 comes from a rolling window in which a winner left and nothing was lost that week. A one-week wing cannot pass any factor above about 1.02. The pause lines are controls, not loss limits. v1 stays on file as a failure.

v2, post-hoc. L1, one bad put week plus the call-sale stop, limit 17.5%. The structural case is 17.26% at 105 puts with no call sale, 17.28% at 102 puts with a 20-contract call sale, and 17.35% at 104 puts with a 10-contract call sale. That is a pass when the call sale filled before the put was sized. If the sale fills after the put is already in at 105, the week can be 17.77% (20 call contracts) or 17.51% (10). That exception was accepted. The sale still goes ahead.

L3, the call buy at a $0.35 debit and 20 contracts, limit 6%. Observed worst drawdown 2.08%. Times 1.5 is 3.1%. The 13-week bootstrap p99 is 5.93% on 20,000 paths and 6.05% on 100,000 paths. The structural case, 48 bets in the busiest 156 weeks, is 5.55%. The worst of those is about 5.9% to 6.1%. The rulebook's own reading: within the line by 0.07 points on the 20,000-path run, and about 6.0% to 6.1% across seeds, with six of ten seeds above 6%. Recorded as on the 6% line, not a pass. The 156-week loss is 5.6%, inside the line. At the highest logged ask, $0.31, the worst estimate is 5.1%.

L2, a bad put sequence with the pauses honoured, has no limit written. The structural case is 21.9%. L4, that sequence plus the call-buy stretch, is 27.5%. Both are unscored. Without the pauses, two full wings are about 35%.

## What this can mean

v2 does not erase v1. A pass under v2 is a pass of a design chosen after the first design failed. L1 is that kind of pass. The call-buy size is not. The 6% line was raised from 3.5% after 3.5% failed, and it was not chosen by a test.
