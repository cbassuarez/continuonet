# Seven of eight additional grounds improve

One chord of preparation raised complete readings from **66 to 94 of 96** and correct joins from **202 to 238 of 240**. All requests played and passed the physical checks. Offering the old lift alone left both counts unchanged. This clears the [planned test](PLAN.md) on additional exercises in the original four keys.

| Written line | Complete before → after | Correct joins before → after |
|---|---:|---:|
| F minor 4/4 | 8 → 12 | 18 → 24 of 24 |
| F minor 3/4 | 6 → 12 | 28 → 36 of 36 |
| A minor 6/8 | 3 → 10 | 12 → 22 of 24 |
| A minor 2/4 | 10 → 12 | 34 → 36 of 36 |
| D minor 4/4 | 9 → 12 | 33 → 36 of 36 |
| D minor 3/4 | 12 → 12 | 24 → 24 of 24 |
| B minor 6/8 | 9 → 12 | 33 → 36 of 36 |
| B minor 2/4 | 9 → 12 | 20 → 24 of 24 |

The F-minor and D-minor 4/4 bass lines are transpositions, with different practice, speed and ending. Grouping those as one shape gives gains on **six of seven shapes**. Both A-minor and both B-minor exercises improve. Neither the individual joins nor the different seeds are independent source works.

The [frozen inputs](panel.json) cross each line with both keyboards, three seeds and both written thirds. Half include a separate finish. The original [measurement](../panel.py) reopens a single preparatory slot only when the ordinary search has failed. Only two of the 28 recovered readings involve a different finger without changing preceding contacts. The other 26 change those contacts, including lifts. Two additional ornament positions are omitted, both on the minor arrival in the F-minor 3/4 ground. No gain requires reopening a complete statement.

The harpsichord reaches 47/48 from 26/48. The organ reaches 47/48 from 40/48. Both remaining faults are on the major arrival of the A-minor 6/8 line, seed 35071. Both fail to hold the assigned E across the first join. The organ also misses the rank and coverage tests. No increase in ornament density or listener preference follows from this result. The early test identifies the third at a fifth of the arrival's duration. It does not require the fifth to be present immediately.

[Per-request results](results.json) · [Breakdowns](summary.json) · [Listening timings](../hearing/README.md)

## Reproduce

Use the sealed [R034 reader](../../round034/README.md) and the [original panel results](../panel.json). The run checks the frozen exercise list and the original measurement code before the first reading.

~~~sh
D=pretrain/round035/transfer
.venv/bin/python -IB "$D/freeze.py"
.venv/bin/python -IB "$D/run.py"
.venv/bin/python -IB "$D/score.py"
~~~
