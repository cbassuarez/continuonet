# When does the third finger arrive?

[Question and window](PLAN.md) · [Conditional comparison](SECOND.md) · [Observation code](settle171.py) · [Full fit](fit.json) · [Conditional fit](second.json) · [Work 5](transfer.json)

**Keep this study offline.** A two-key entrance often becomes a three-key grip shortly afterwards. The preceding hand helps to predict some of those changes, but a shuffled control also scored well on development. The test concerns the timing of support after a move. It gives no evidence that the player should change register in the first place.

## What was counted

Use the same credited local ACoRD material and alignment as [R022](../round022/movement/README.md). Seven musicians each played five takes of five works. The 175 takes contain five distinct works. Works 1–3 supply the fit, 4 selects among the candidates and 5 checks transfer. The musicians recur and the works have previously been studied. These observations do not identify a player's fingering or intent.

The upper-hand midpoint travels at least five semitones. A 45–250 ms space counts first as a breath. Otherwise observe support 120 ms into the arrival. For a light entrance, look for three distinct keys held together at least 35 ms, up to 750 ms after arrival and at least 75 ms before the next bass. The [plan](PLAN.md) specifies the other eligibility restrictions. The future window supplies labels only.

| Works | Distant | Eligible | Breath | Full | Third key later | Remained light |
|---|---:|---:|---:|---:|---:|---:|
| 1–3 | 457 | 409 | 193 | 65 | 79 | 72 |
| 4 | 261 | 215 | 62 | 52 | 73 | 28 |
| 5 | 278 | 254 | 97 | 42 | 63 | 52 |

The last column includes moving pairs. Only 14 of its 52 examples on work 5 held to exactly the same two pitches. On this work 63 of 115 eligible light entrances filled in later. Counting the first simultaneous grip alone obscures those differences.

## What transferred

The joint four-way comparison selected the inherited recent-history model on work 4. On work 5 its average log loss was 1.3001, compared with 1.3100 for eight-step backpropagation and 1.3163 for the longer model. The current-position fit did better there at 1.2699 but was not selected on development. Full derivative and small-sample checks are recorded in [fit.json](fit.json).

A separate comparison retained all three earlier probabilities and learned only the split between delayed and sustained light support. The selected distant recent-history split scored 1.2843 on work 4 and 1.2683 on work 5, compared with 1.3113 and 1.3001 for the inherited split. The shuffled comparison was stronger on work 4 at 1.2728 and weaker on work 5 at 1.3190. Lower is better. A favorable single transfer work cannot resolve whether the context is general. No coefficients from this experiment enter R172.

## Reproduction

Use the original R022 local inputs with the recorded hashes. The saved fits precede evaluation. The following reads the existing comparisons.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -IB pretrain/round171/learn171.py verify
.venv/bin/python -IB pretrain/round171/split171.py verify
```
