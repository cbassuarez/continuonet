# Hearing the last bass as the start of a gesture

The [recorded endings](../terminal/README.md) contain 173 verified dominant to tonic arrivals from seven musicians playing five pieces. The fit uses works 001–003 only, 105 takes. The 33 and 35 takes of 004 and 005 were held out of this fit. Both works have been examined before. Predictions cannot establish historical prevalence or transfer to an organ or a half cadence.

[Plan](PLAN.md) · [Fit](train.py) · [Results](results.json) · [Model](closing54.json)

Each training work and performer within work gets equal mass. The three outcomes are a distinct held upper spread, a repeated pitch or short pattern, and the remainder. The remainder includes compact attacks, silence and ambiguous cases. The fitted masses are 35.24%, 9.52% and 55.24%. R054 uses these probabilities for proposals over sufficiently long terminal tonic chords. It keeps the ordinary reading on a decline. The split of continued motion into a neighbor, a shake or a broken chord plus shake is editorial, as are the length and instrument restrictions. No extra closing motion is proposed on a streaming preview.

## Why keep a simple distribution?

| History | Loss 004 / 005 | Brier 004 / 005 | Loss with musician excluded |
|---|---|---|---|
| None | .859 / .900 | .551 / .569 | .897 / 1.005 |
| Four intervals | .840 / .784 | .556 / .468 | .960 / .949 |
| Sixteen intervals | .853 / .769 | .566 / .456 | .984 / .938 |

A four- or sixteen-interval history improves raw log loss. Both lose Brier score and musician-excluded log loss on work 004. The checkpoint uses the trained marginal. Most takes are repeated performances of the same few endings.

## Timing

Twenty-seven post-bass ascending three-key spreads, within an octave, supply four equally probable pairs of gaps. Group by total width, splitting observation mass at quartiles, then retain each group's two weighted mean gaps. The [player](../spread54.py) keeps every carried or resolving key fixed, uses the first attack as anchor, and delays only the free keys. A single free entry gets the total width. Applying the fit to partial grips and measuring from a locked key are engineering choices.

| Held work | Three fresh entries | Ordinary roll / closing gap energy in ms | With no earlier carry | Energy in ms |
|---|---:|---|---:|---|
| 004 | 12 | 94.84 / 50.90 | 4 | 53.97 / 47.94 |
| 005 | 9 | 155.40 / 79.34 | 1 | 163.78 / 44.07 |

Energy score compares both gaps jointly. Lower is closer to the measured attacks. The no-carry comparison is especially sparse. Work 005 contributes zero no-carry cases among the 33 matched takes. This test supplies evidence about timing once a spread is chosen, with no evidence of listener preference or the frequency of extravagant endings.

Reproduce using the authorized local ACoRD archive, alignment and R053 player with `.venv/bin/python -IB pretrain/round054/close/train.py`. The raw music stays local.
