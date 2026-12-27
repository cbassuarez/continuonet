# A hand can breathe and still come back light

At the marked C-major change on seed 24034 the harpsichord has 80.25 ms
of silence in both register shifts. One arrives on three upper keys, the
other on two. The old label assigns both to breath. The new observation
keeps the distinction. A third offer opens the pause to 90.974 ms and
still has three keys. On organ the corresponding gaps are 80.76, 80.76
and 90.731 ms. [All eight verified readings](checks.json) include the
nearby alternatives, probabilities and MIDI digests.

**Keep this a diagnostic for explicitly marked clauses.** On previously
studied musicians in a held work, the new split beats the pooled control.
When each test musician is also removed from training the result reverses.
The examples verify distinct feasible actions. They cannot establish
which one a musician would choose.

## Single-player interface

Package [join24.py](join24.py) and [join24.json](join24.json) together in
`r024/join/`. The current model weights remain in `r022/movement/weights/`.
Inside a verified R024 player the caller can use the following.

~~~python
from r022.travel import observation
from r024.join import join24

mass = join24.predict(base, event, coarse='recent_float')
control = join24.predict(base, event, model='pooled', coarse='recent_float')
outcome = join24.describe(observation(offer, event))
if outcome is not None and mass is not None:
    category = outcome['joint']
    weight = mass[category]
~~~

* Predict on the common outgoing performance before comparing candidates.
  Only the written destination and history available 120 ms into the outgoing
  bass are needed. An unavailable outgoing grip returns `None`.
  The default `recent_float` preserves R022 recent probabilities.
  `coarse='current'` uses the existing int8 current-grip model. The archived
  runtime has no int8 recent file. That comparison stays offline.
* `near`, `thin` and `full` retain their old probability. The other two
  entries `thin_breath` and `full_breath` sum to the former breath mass.
  `model='kept'` selects the predeclared work-transfer result. The explicit
  `fitted` and `calibrated` options coincide because development selected
  temperature 1. The `pooled` control uses 0.591702 for a reduced arrival
  conditional on a distant breath. Keep that control available.
* Describe each **completed** candidate using its own verified contacts.
  A nearby move retains one category even if its physical gap is long.
  Unsupported observations have no category. A three-key shift and another
  three-key shift differing only in the length of a qualifying pause still
  share one category. Group offers by realized category before sampling so
  duplicates cannot multiply its weight. Protect the first legal offer or
  make a separate documented choice within that category. Preserve the
  caller's clearance, fingering, cadence and written-motion checks.
* The package test deletes later attacks, clips sustained endings and
  removes all but the visible tempos and required written facts. Masses
  agree for four model options under both coarse policies on all eight
  verified placements. Independent MIDI observations agree with the
  model's labels. Threshold checks cover 44.999, 45, 250 and 250.001 ms,
  retained contacts, missing grips and inconsistent earlier labels.

## Training

The [plan](PLAN.md) uses the [R022 movement study](../../round022/movement/README.md)
and original ACoRD archive. We compare every retained feature, older input,
support mask and coarse label to the hash-pinned extraction. There are
35 manually linked takes and 140 estimated by the original aligner.
The seven musicians play five works five times each. These are dependent,
previously studied observations. Treat upper keys as a proxy for the hand
in the performances. Actual right-hand assignments are available in the
player. There are no human finger or breath labels.

The two outside sounding upper keys give a register midpoint 120 ms after
each bass attack. Movement of at least five semitones is distant. One or
two upper keys define a reduced grip. A complete upper release lasting
45 through 250 ms before the new attack defines the breath. Longer gaps
are excluded. An arpeggiated attack can look thin at this cut.

| Works | Near | Thin | Full | Thin with breath | Full with breath |
|---|---:|---:|---:|---:|---:|
| 1–3 train | 6,490 | 169 | 68 | 154 | 66 |
| 4 development | 1,874 | 122 | 64 | 66 | 9 |
| 5 test | 3,163 | 123 | 44 | 78 | 33 |

For each task assign equal mass to eligible musicians, works per musician,
takes per work and examples per take. Among the 220, 75 and 111 breaths
this leaves 70, 22 and 29 eligible takes, respectively. Only six musicians
have such an observation on work 4. The training split has 20 of 21
musician–work combinations. Weighted effective counts of rows are 90.6,
22.9 and 49.8 before considering dependence.

[Fit selections](fit.json) use a ridge multinomial model with no penalty
on intercepts. Training means and scales set the inputs. Three feature
blocks add outgoing posture then two recent completed joins to the score
and estimated clock. Work 4 selects penalties, feature blocks and optional
temperature. The implementation checks gradients and Hessians against
central differences. The archive never supplies a current arrival time,
grip or length as an input. Only relative feature weights and aggregate
assessment leave the local workspace.

### Predicting the grip given a distant breath

[Held losses](results.json) are natural-log losses per eligible example and
binary Brier losses. Each column uses the same weighting.

| Predictor | Work 4 log | Work 5 log | Work 5 Brier |
|---|---:|---:|---:|
| Pooled | .57190 | .65610 | .2316 |
| Temperature-adjusted pooled | .48373 | .65214 | .2297 |
| Score and clock | .51655 | .59299 | .2040 |
| Current grip, selected | .46949 | .60127 | .2089 |
| Recent | .49744 | .56976 | .1958 |
| Displaced training labels | .58296 | .72110 | .2613 |

Four of seven test musicians improve against the weighted constant and the
25 annotated breaths improve from .56804 to .55258. Five-bin calibration
error nevertheless rises from .0543 to .0848, and the temperature-adjusted
constant has better development Brier loss. The recent model wins on work
5 but lost on work 4. No retuning follows that observation.

A [post hoc transport check](sensitivity.json) refits the selected block
and penalty seven times. Each musician is omitted when estimating their
own held predictions. Loss becomes .74562 against .70524 for the analogous
constant, with three of seven improving. Hyperparameters had already been
chosen using work 4, so this is a sensitivity check. Only one training breath
and no test breath match four quarters on both sides, two accented positions,
three outgoing keys and estimated time of at least 2.5 seconds. On seed
24034 the predicted reduced share within breath is .9401. It should not be
interpreted as a reliable probability for that particular passage. Total
breath mass under the ordinary recent policy is only .02734.

### All distant arrivals and silence length

| Four-way conditional loss | Work 4 | Work 5 |
|---|---:|---:|
| Pooled joint | 1.4822 | 1.3639 |
| Direct joint, selected recent | 1.2865 | 1.3748 |
| Independent grip and breath | 1.3279 | 1.2584 |
| R022 recent float plus pooled split | 1.1879 | 1.3120 |
| R022 recent float plus selected split | 1.1412 | 1.2995 |

The independent predictor wins on work 5, changing the older coarse masses.
It stays offline. The direct four-way model loses to the constant on that
work. The selected duration regression improves mean absolute error from
53.78 to 39.31 ms on work 4 and 54.53 to 53.22 ms on work 5. Four test
musicians improve. This modest held advantage leaves uncertainty far
larger than the roughly 10 ms difference between the illustrated full-grip
offers. Duration remains descriptive. No generated silence is imposed.

## Reproduce

Run from the repository root with the original credited local ACoRD ZIP,
R022 comparisons and sealed R024 archive. Fitting stores the full frozen
experiment only in ignored `local/round024/join/`. Testing checks its digest
and all input code before consuming the held labels.

~~~sh
.venv/bin/python -IB pretrain/round024/join/fit.py fit
.venv/bin/python -IB pretrain/round024/join/fit.py test
.venv/bin/python -IB pretrain/round024/join/check.py
.venv/bin/python -IB pretrain/round024/join/sensitivity.py
~~~

Source and derivatives are subject to the [ACoRD terms](../../../player/ACoRD-LICENSE.txt)
and [project credits](../../../player/SOURCES.md). Adam Štefunko, Suhit
Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025),
[ACoRD](https://hdl.handle.net/11234/1-5963), CC BY-NC-SA 4.0.
The adaptation estimates aligned upper postures, conditional grip sizes,
silence intervals and statistical predictors. No source MIDI is included.
