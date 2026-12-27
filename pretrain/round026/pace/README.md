# Pace and repeated activity

**Pace alone does little. An earlier gesture adds useful information even after allowing for the player's activity rate.** On work 4 the same gesture from another take by that player predicts better. This is consistent with personal habits and position effects. Keep the audible [R025 test](../../round025/README.md#listen) opt-in.

[Plan](PLAN.md) · [Implementation](pace.py) · [All results](results.json)

| Predictor, mean log loss in nats | Work 4 | Work 5 |
|---|---:|---:|
| Written and recent | .61127 | .52006 |
| Add previous tempo | .61292 | .52147 |
| Add earlier activity alone | .57529 | .49055 |
| Add tempo and earlier activity | .56941 | .49009 |
| R025 recent plus single old cue | .53741 | .44301 |
| Tempo, earlier activity and old cue | .51357 | .43126 |
| Reassign cue among same-player takes | .51337 | .43699 |
| Wrong position in the same take | .51600 | .44270 |

I reused the [R025 alignment and split](../../round025/returns/README.md). Only 15 written pairs support work 4's 375 comparisons and 30 support work 5's 824. Work 4 has six players and work 5 has seven. The new baseline uses the last four observations, median realized seconds per quarter over at most six preceding contiguous intervals, predicted span, and the earlier activity rate excluding the designated cue. The two log time features are linearly dependent with log duration here. The fixed ridge penalty makes their inclusion a reweighting of those coordinates. A separate model estimates the expected earlier observation given its own clock and the background rate. Its residual modifies the baseline log odds. The training exposures, weights and penalty follow R025.

The old cue reduces loss on manually aligned pairs from .559 to .504 and .552 to .485. The mean gain when refitting without each musician is .060 and .071. Five-bin calibration errors are .126 and .073. On the same-position neighboring-take comparison, work 4 favors the neighboring take .49652 to .51357. The 822 paired cases on work 5 favor this take .43192 to .43857.

Exact reassignment averages the loss for every possible substitute in the same player and position group, including the observed cue. Only 32 of 85 and 72 of 193 groups actually vary across takes. The correct assignment helps two of six and four of seven players respectively. These controls change only the old activity bit while retaining the actual clock and other history. They test whether the bit is distinctive within a performance. They do not establish intentional imitation or an aesthetic preference.

Rebuild the R025 returns rows, then use the project interpreter with one numerical thread.

~~~sh
.venv/bin/python -IB pretrain/round026/pace/pace.py
~~~

The [ACoRD terms](../../../player/ACoRD-LICENSE.txt) and [credits](../../../player/SOURCES.md) apply. The analysis exports aggregate measurements only.
