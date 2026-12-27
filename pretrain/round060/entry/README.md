# Should the player start a rising spread?

**A prior two-key grip adds information.** On both reserved ACoRD works, a profile of earlier dyads and triples improved prediction of a short ascending spread versus a compact attack. The primary estimate uses the intended keys as an unordered set. It can run before the first press. The profile is invariant to the order of earlier groups, and the more expensive order-dependent extension lost on one work. This supports testing a conditional opening decision on the keyboard. It does not establish legality, a percentage of grips to alter, or a general preference for arpeggios.

[Plan](PLAN.md) · [Scores and controls](results.json) · [Consistency checks](checks.json) · [Portable evaluator](entry60.py) · [Coefficients](entry60.json)

## Evidence

Reuse the pinned ACoRD measurements from [R048](../../round048/roll/README.md) and [R059](../../round059/contacts/README.md). No new music. Work-balanced fitting uses 283 ascending and 856 compact grips from 219 written positions in 104 takes by seven musicians on works 001–003. Work 004 supplies 92 / 318 rises from 68 positions and 005 supplies 112 / 377 from 102 positions. Both have been seen in earlier comparisons. Repeated takes and overlapping histories do not provide independent works.

A fresh target starts at or after the measured bass, with no earlier held upper key detected by R048. Exactly three distinct keys in one octave attack by 240 ms and at least 61 ms before the next bass, with at least 32 ms in common. A rise ascends with adjacent attacks at least 8 ms apart over a total of at least 48 ms. Compact means a total under 48 ms in any order. The intended keys are inferred from the observed pitches alone. Neither the order, first delay, future release nor current measured duration reaches the model. Other shapes enter only a separate specificity control as negatives.

| Forecast, lower log loss is better | 004 | 005 |
|---|---:|---:|
| Constant | .5473 | .5394 |
| Duration, quarter estimate, downbeat | .5208 | .5216 |
| Add pulse, bass function, figures and intended grip | .5477 | .5320 |
| Add previous three-key groups only | .5003 | .4746 |
| Add previous two-key groups only | .4817 | .4931 |
| Both sizes without earlier hold frequencies | .4737 | .4637 |
| **Both sizes plus hold frequencies** | **.4710** | **.4532** |
| Also emphasize latest four positions | .4759 | .4456 |
| R025 recent four | .4933 | .5129 |
| R025 sixteen | .4976 | .4633 |
| R025 full contiguous prefix | .5134 | .4640 |

Each work scores musicians, takes, then opportunities equally. The primary model beats R025 sixteen for 5/7 musicians in each work. Brier scores are .1553/.1485 versus .1652/.1504. There is overprediction of rising grips. Predicted mass is .264/.281 against .237/.230 observed, with five-bin calibration error .028/.051.

**Important reversals.** Excluding each test musician from training preserves the gain over prior triples (.6057→.5589 and .5917→.5639) but loses to the corresponding R025 sixteen (.5500/.5178). With ≥450 ms available, the primary model remains better than R025 recent and sixteen (.4869/.4592). Conditioning further on the lowest key attacking first, it loses to recent on 004 (.7207 versus .6793). This is a biased target filter because all ascending grips start low. Restricting that subset to a previous three-key observation 5–16 positions back reproduces the 48 and 103 R054 sites. Here the primary losses are .5915/.4130 versus R025 sixteen .6873/.4780. The latter subset cannot establish universal transfer.

Swapping in another musician's take at the same written position gives .5633/.5762. Swapping only the take by the **same** musician gives .4884/.4523, marginally stronger on 005. Reversing the prefix leaves the primary estimate exactly unchanged. With the extra recent-four features reversing the prefix scores .4713/.4573. The mean within-take training-label shuffle scores .5542/.4806. Including fresh irregular and descending groups as negatives scores .4676/.4505. None of this identifies a specific sequence that the performer intended to repeat.

## Reproducing the forecast

Run from the repository root with the existing local study inputs.

```sh
.venv/bin/python -IB pretrain/round060/entry/fit.py
.venv/bin/python -IB pretrain/round060/entry/check.py
```

Only [entry60.py](entry60.py) and the adjacent [entry60.json](entry60.json) are needed at inference. The output is a conditional probability. The existing hand, duty and timing guards decide availability. A carry **now** excludes a fresh opportunity. Earlier intervals with carries remain observable.

* Before a proposed opening call `predict(keys, bass, quarters, period, strong, pulse, marked, tonic, previous, history)`. Supply three unordered MIDI keys, current bass MIDI, written duration in quarters, median seconds per quarter over the last six contiguous completed bass spans or 0.7 without history, downbeat flag, denominator-pulse flag including downbeat, explicit figure flag, tonic pitch class, previous written bass MIDI or None, and the preceding observations.
* After each committed interval append `observe(bass, duration, contacts)` to history. Duration is elapsed seconds to the next anchor. Contacts are (MIDI, onset seconds, release seconds) relative to the current anchor. Include earlier holds with negative onset and exclude all official bass notes. Include intervals without a recognized grip. Reset at a break in valid bass alignment. The routine clips releases at the boundary. A previous two-key spread needs ≥24 ms, a triple ≥48 ms. These earlier measurements may occur over a held key. The R025 comparisons preserve the older R054 three-key inventory. These are different prefix measurements.
* The tests recover 16,122 observations after deleting all later attacks and clipping all continuing releases. All 11,304 intended key permutations yield the same probability. Masking only the latest dyad while leaving previous holds and the written clock intact changes the predicted decision for an average 4.31% / 5.19% of shared uniform draws at the 142 / 241 sites with such a dyad. Actual keyboard acceptance is untested.

Derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). The aggregate weights use the [credited local sources](../../../player/SOURCES.md) under [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). No source event or MIDI is exported.
