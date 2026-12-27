# How much of the bass note sounds?

**Use this model to inspect articulation. Keep it out of the player's release decisions.** A model using four completed bass spans won the [registered distribution comparison](PLAN.md) on both evaluation works. Its estimate of the probability of a very short note was too high on both. The observed short release that prompted the study falls in that unreliable tail.

[Fit and evidence](study.json) · [Portable predictor](bass23.py) · [Fitted weights and source pins](bass23.json) · [Independent checks](checks.json)

## Why the distinction matters

In the linked [opportunity study](../practice/README.md), a light F3 leading to E3 lasted 319 or 1,217 of 1,440 ticks. The short version covers roughly 22% of the interval to the next attack. The longer covers 85%. A group of short releases could reflect deliberate detachment, a single performer or a recurrent written pattern. A statistical tail alone cannot identify the cause.

All 35 training examples with that written 1.5-quarter duration come from **one score position**. None shares its pair of metrical flags. The descending semitone appears 1,023 times across other contexts. Neither a performer-specific convention nor a mandate to sustain the F follows. This study uses the previously documented case to motivate the question. It fits and checks only the measured recordings.

## What the keys tell us

The target is the fraction of the interval from a verified bass attack to the next one covered by the current physical MIDI note. Clip at one. If a key remains down at the next attack, full coverage is known then. The predictor gets no information about how much longer the key remains depressed. This measures physical key duration. The instrument can sound for a different time.

The [extractor and fit](fit.py) check archive, alignment, parser and plan hashes. The [existing alignment checks](../../microrhythm/pair_scan.py) require both MIDI pitches at their assigned onsets and continuous written score time. Use the raw note duration and onset difference at the source parser's microsecond resolution. Each written bass attack appears once regardless of changes of figure. All observations are local.

| Work | Written positions | Verified spans | Below .25 | Overlap | Manually aligned spans |
|---|---:|---:|---:|---:|---:|
| 001 | 84 | 2,716 | 59 | 1,093 | 540 |
| 002 | 113 | 3,671 | 42 | 1,655 | 723 |
| 003 | 80 | 2,647 | 202 | 712 | 521 |
| 004 development | 93 | 2,826 | 10 | 1,273 | 559 |
| 005 held | 131 | 4,262 | 39 | 1,396 | 867 |

Seven musicians × five takes × five works give 175 performances. The 16,122 spans represent 501 written positions. Another 175 terminal positions, 636 missing anchors, 596 discontinuities and 881 spans outside the inherited 0.16–2.5 seconds per quarter alignment guard are excluded. Seven spans end exactly at the next onset and 6,129 extend beyond it. Histories restart at every gap and take boundary. Automatic alignments can mistake another voice for the bass. These works had prior exposure in ContinuoNet studies. The split is specific to this predictor.

## Fixed comparison

Training uses 9,034 spans in 001–003. Each work gets equal weight, then each musician, take and eligible span within its parent. A seven-bin softmax minimizes weighted mean negative log likelihood plus half the sum of squared coefficients weighted by .003 on slopes and .0001 on intercepts. The full-batch BFGS optimizer uses Armijo step reduction and a maximum absolute gradient tolerance of 2 × 10⁻⁸. The JSON contains all arms including failures.

| Input | Train loss | 004 loss | 005 loss |
|---|---:|---:|---:|
| Pooled intercept | 1.5735 | 1.3743 | 1.5935 |
| Written span | 1.5568 | 1.3981 | 1.5643 |
| Add beat | 1.5456 | 1.3991 | 1.5650 |
| Add directed bass motion | 1.4909 | 1.3632 | 1.4277 |
| Add last gate | 1.4702 | 1.3421 | 1.4010 |
| Last two gates | 1.4505 | 1.3195 | 1.3917 |
| **Last four gates** | **1.4329** | **1.3098** | **1.3901** |
| Train on swapped four-gate histories | 1.4371 | 1.3139 | 1.3935 |
| Test frozen four-gate weights on swapped histories | 1.4481 | 1.3128 | 1.4136 |

Loss is nats per observed bin. Lower is better. Whole histories were swapped among takes by the same musician at the same written position with the same history length. This preserves style habits and score cues. The actual input values changed in 2,129 of 2,826 and 3,668 of 4,262 evaluation rows. The gain over a swapped history is small in 004. This is a matched predictive comparison, with no causal estimate of human intent.

* With all four prior gates and an exchangeable take, the four-gate model scores 1.2046 versus 1.2075 on swapped inputs in 004 and 1.3690 versus 1.3924 in 005. There are 1,657 and 3,220 such spans. Among manually aligned spans the corresponding comparisons are 1.2838 versus 1.2951 and 1.3108 versus 1.3222.
* With each tested player absent from training, four gates improve on the score-only pitch arm for five of seven players in each evaluation work. Musicians 6974 and 8627 reverse the effect in 004, 8352 and 8627 in 005. In 005 the two-gate arm beats four when the musician is absent, 1.4370 versus 1.4396.
* Written span loses to pooled in 004. Adding beat loses to span. Directed motion fails the 004 ranked probability score gate. One and two prior gates fail the shuffled-training comparison in at least one work. The four-gate arm passes the registered diagnostic checks. The package keeps `promotion=false`.

## Calibration limits

The ranked probability score averages squared errors of the six cumulative probabilities. The short-tail Brier score measures only the first bin. Reliability tables in [the study](study.json) give interval boundaries, raw count, weighted predicted frequency and weighted observed frequency. ECE is the mass-weighted absolute difference across bins. No probabilities were tuned on either evaluation work.

| Check | 004 | 005 |
|---|---:|---:|
| Ranked score, pooled → four | .1196 → .1117 | .1363 → .1076 |
| Forecast below .25 | 3.30% | 2.40% |
| Observed below .25, weighted | 0.33% | 0.93% |
| Short-tail Brier, pooled → four | .00439 → .00680 | .00991 → .01086 |
| Most probable bin ECE, four | .0787 | .0361 |

**The pooled predictor does better on the short-tail Brier score.** Training work 003 contributes 202 of 303 short examples. Only 10 and 39 occur in the evaluation works. Use the joint loss to assess the overall distribution. Avoid a numerical threshold for correcting a single short contact.

## Portable use

```python
from bass23 import predict, evaluate

p = predict(written=2., beat=0., meter='3/2', bass=48, next_bass=50,
            history=[.71, .92, .96, .84])
observed = evaluate(.87, p)
```

* Supply the full written duration in quarters and first-slot offset within the bar. A signature n/d has bar length 4n/d quarters and denominator pulse 4/d. A numeric meter means that many quarters with quarter pulses. Phase tests use distance to an integer multiple within 10⁻⁷. The predictor uses log₂ quarters clipped to ±3, downbeat and denominator-pulse flags, then signed and absolute motion divided by 12 and clipped to one octave, a repeat flag and a leap above five semitones. Raw register is a support diagnostic.
* Supply up to four completed bass fractions in chronological order. Each lag contributes fraction minus .5, a below-.25 flag and a presence flag. Missing lags use three zeros. All features are centered on the weighted training mean and divided by the weighted training standard deviation floored at .2. Neither elapsed tempo nor a future release is an input.
* For the observed value, integrate MIDI time to the current key release and to the next written bass attack. Divide the first duration by the second. Skip a terminal bass. The intervals start at 0, .25, .50, .70, .80, .90 and .975. The last includes one. `evaluate` returns observed bin, mass, loss and the lower and upper cumulative limits for that entire bin. The reported mean uses training within-bin means.
* Training covers durations .5 to 8 quarters, bass MIDI 38 to 63, and directed motion −12 to +12 semitones. `support` includes inclusive range flags, history length and training exposure counts by duration, duration with both phase flags, interval, and all of those conditions jointly. These counts include repetitions. Joint support exists for 1,228 of 2,826 and 2,009 of 4,262 evaluation observations. The model can extrapolate outside that support.

Run from the checkout root with the authorized local archives present

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -B pretrain/round023/bass/fit.py
.venv/bin/python -B pretrain/round023/bass/check.py
```

The check replays every verified span from earlier committed fractions, reproduces the selected mean loss for each work, tests lag truncation and copies only `bass23.py` and `bass23.json` into an isolated Python process with site packages disabled. The ignored diagnostic file contains aggregates only. No player, sampler, MIDI or recording is distributed by this study.

Adapted from [ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), through the project's alignment, normalized key coverage, grouped fit and evaluation. Retain [source credits](../../../player/SOURCES.md), noncommercial use and [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt) when sharing adaptations.
