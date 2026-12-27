# Timing within an arpeggio

**Keep ordinary R049 spread widths in milliseconds.** In a broader performance sample, attack gaps have a weak dependence on quarter duration. Applying that trend to the original fresh grips made predictions worse when the quarter was estimated from the previous bass. Long continuous waves have very little direct support.

## What was measured

Count each uninterrupted run of ≥3 distinct upper keys over one bass. Keep moves of 2–12 semitones between chord tones, adjacent attacks 16–320 ms apart, no unlicensed intervening notes, and at least one move of a minor third or more. Include other held voices. Require the three-key rising subset to have at least 32 ms of overlap across all three notes. See the [plan](PLAN.md), [aggregate results](results.json) and the two [subsequent controls](CROSS.md). Decoding and splits use the [pinned R059 loader](../contacts/observations.py).

| Group | Training 001–003 | 004 | 005 |
|---|---:|---:|---:|
| Three strikes | 739 | 278 | 279 |
| Three rising, held together | 699 | 269 | 248 |
| Written positions with these rises | 122 | 48 | 52 |
| Rise gaps, 10th / median / 90th percentile in ms | 34 / 68 / 114 | 36 / 76 / 122 | 41 / 76 / 130 |
| Median absolute difference of two gaps, ms | 24.7 | 27.3 | 32.3 |
| Median within-rise SD / mean | .185 | .177 | .203 |
| At least four strikes | 35 | 63 | 20 |
| At least six strikes | 0 | 0 | 1 |

Of 699 training rises by six musicians, 641 began within −45 to +120 ms of the bass. Their first and second gaps have separate medians of 66.9 and 69.0 ms. The median signed overlap from one onset to the preceding release is +931 ms, reflecting the held-grip condition. Only three have another upper pitch held throughout the rise. Performed key contacts do not identify a particular hand, a style label or the player's intention.

The 35 longer training runs come from 19 written positions and four musicians. Thirty sustain every key at the end. Only five reverse direction and four repeat a key. Gaps have a median of 52 ms and within-run SD / mean of .291. Held median gaps are 70 and 121 ms. Both fitted pace slopes do worse than a fixed training speed on each work. The secondary search across bass changes finds seven training runs of at least six strikes, and only two have every gap within 60–260 ms. There is no calibrated continuous-wave rate here.

## Comparing speed and variation

Weight works, musicians, takes and runs equally in order. Fit on works 001–003 alone. The outcome is the log of the run's mean gap in ms. The geometric training gap for rising sustained triples is 60.62 ms at a geometric 874.22 ms per quarter. The pooled elasticity is .082, which predicts about 6% longer gaps as quarter duration doubles. Centering log quarter and log gap within work and musician gives .437. This larger estimate is sensitive to removing anticipations. Actual elapsed time between the bass and its successor is an observation unavailable at entry.

| Prediction for these broader rises | 004 log RMSE | 005 log RMSE |
|---|---:|---:|
| Fixed milliseconds | .5021 | .4783 |
| Proportional to quarter duration | .6465 | .5111 |
| Pooled slope | .4853 | .4669 |
| Within-work and musician slope | .4754 | .4462 |

At fixed total width the first gap occupies .3111, .4213, .5051 or .6525 of the width at equal mass, using weighted training quartile centres. The second takes the remainder. The distribution's first-gap continuous ranked probability score is 12.09 and 12.94 ms on the two held works versus 17.58 and 16.87 ms for equal division. This comparison conditions on the actual observed width. Neither choice predicts what width to use.

## Check against the actual R049 support

The [secondary comparison](strict.json) keeps the original 92 and 112 held fresh rises and R049's twelve weighted widths. Calculate the two-gap energy score in ms. Lower is better. Late mass is the chance the third key would miss 240 ms after the bass given the original opening offset, before other physical constraints.

| Candidate distribution | 004 | 005 | Late mass 004 / 005 |
|---|---:|---:|---:|
| Original R049 | 21.84 | 22.49 | 5.37% / 4.42% |
| Width scaled by the pooled slope and observed quarter | 22.15 | 22.31 | 8.23% / 5.84% |
| Width scaled using median recent quarter | 21.98 | 22.52 | 6.76% / 5.40% |
| Original widths, four independent fractions | 21.62 | 22.36 | 5.37% / 4.42% |
| Full broader empirical distribution | 21.81 | 22.14 | 15.56% / 15.62% |

On the 81 and 100 cases with a verified preceding interval, substituting that interval into the pooled scaling loses on both (.05 and .04 ms). The recent-quarter estimator uses R022's up to six preceding intervals and its 700 ms fallback. The measured split variation is promising, but its advantage over R049 is small and post hoc. Choosing it for a played gesture requires physical checks after timing, rehearsal and separate evidence on actual performance. These are exposed archival comparisons, without new data or player changes.

## Reproduction

```sh
D=pretrain/round059/pace
.venv/bin/python -IB "$D/analysis.py"
.venv/bin/python -IB "$D/strict.py"
.venv/bin/python -IB "$D/check.py"
```

No music or individual runs exported. Aggregate observations derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). See [credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt).
