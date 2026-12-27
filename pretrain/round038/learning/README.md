# Which neighboring finger is free?

**The signed-byte model chose a legal route first at 132 of 175 held arrivals. A free-finger check got 131.** The original proposal order got 58. Exactly 132 arrivals had any legal option. With full checking and fallback, all orders reach the same 132. The model saves one verification over the free-finger rule on this internal test.

**Keep this an optional study.** On 29 of those 132 arrivals, sorting by confidence changes which voice receives the turn from the fifth to the third. The labels say whether a finger can move. They supply no musical reason to prefer either voice. The only improvement in first-choice success over the free-finger order is on an exposed B-minor harpsichord example at seed 28004. The 80 eligible held sites with additional seeds tie the simpler order. No rule about greater ornament at a half cadence follows.

## What supplied the labels

[Plan](PLAN.md) · [Source and split hashes](split.json) · [Teacher](collect.py) · [Results](results.json) · [Selection audit](audit.json)

R028's original test exercises and R035's original transfer exercises are previously exposed development material. The 192 original requests plus 192 additional requests at four new seeds give 384 distinct MIDI schedules from the ordinary sealed R036 player. No recording, score excerpt or listening vote supplies a label. The twelve written designs form ten groups by the relative pitch classes of their bass lines. This also collapses F minor and D minor in 4/4, and A minor and B minor in 6/8, across changes of register, endings, duration and instrument. The split was fixed before labeling. No separate R038 transfer cases were consulted.

| Split | Shapes | Requests | Whole readings correct | Sites with proposals | Routes | Legal routes |
|---|---:|---:|---:|---:|---:|---:|
| Fit | 5 | 180 | 169 | 178 | 571 | 238 |
| Calibration | 2 | 68 | 60 | 65 | 227 | 83 |
| Internal test | 3 | 136 | 122 | 175 | 499 | 208 |

All 384 native readings played. Exclude 33 that failed at least one R035 whole-reading check of aligned voices, tied root, early third or coverage. Of 960 written joins, 881 were in complete readings. Of those, 298 had no reservation marker. For those joins only, a literal root in both exact grips and a single crossing contact may stand in for that marker at the R037 eligibility check. An inspection copy supplies the two provenance fields. The proposal, physical checks and validation use the real, unaltered reading.

The R037 filters admitted 423 slots. Five had no possible pitch and time proposal. The rest yielded 1,297 candidates, including **43 distinct sites** with natural ties and no reservation. The delayed turn keeps the principal's outer bounds, uses a 108 ms neighbor separated by two 14 ms lifts and only begins after the early chord. Label one requires the original principal finger on both sides, an auxiliary finger one step in the direction of travel, unchanged other contacts and assignments, and the full R037 and native checks. Of the 768 negatives, 559 lacked a fixed fingering, 188 only allowed another finger direction or distance, and 21 had transfers on the host. Every route was evaluated against the untouched schedule in isolation.

## What was learned

The [runtime](rank38.py) reads only the original right-hand assignments overlapping the proposed auxiliary, the proposed three tick triples, role, direction and written slot bounds. Its 21 features describe pitch geometry, timing, hand span, finger availability and ordering. It never sees the solved auxiliary finger, the outcome, reservation history, seed, title, school, instrument identity or source ID. The [fit](fit.py) gives equal weight to each training shape. A ridge logistic head uses 35 or fewer Newton updates, with a separate two-parameter calibration of its log odds on two shapes. The [export](rank38.json) stores 21 signed coefficients with one scale and floating bias, plus the full-precision reference. Nineteen of the signed coefficients are nonzero.

The free-finger rule prefers routes with no principal transfer, an adjacent finger within the hand and no overlapping claim on that finger. It retains all alternatives. Stable ties use fifth down, fifth up, third down, third up. For log loss and Brier, this rule and each simpler grouping use shape-weighted training frequencies with one success and one failure added per group. Shuffled labels are permuted within shape separately for training and calibration. The internal test is unchanged.

| Ranker | Log loss, nats | Brier | First legal / 175 | Checks through success or exhaustion |
|---|---:|---:|---:|---:|
| Pooled, original order | .67994 | .24342 | 58 | 309 |
| Role and direction | .67544 | .24111 | 86 | 258 |
| Without finger information | .71040 | .25669 | 86 | 256 |
| Shuffled teacher | .67993 | .24310 | 75 | 294 |
| Free adjacent finger | .02572 | .00389 | 131 | 207 |
| Full precision | .02017 | .00372 | 132 | 206 |
| Signed byte | .02021 | .00372 | 132 | 206 |

The planned internal criteria pass. Losses average routes within each shape, then shapes equally. Checks count the proposed routes tried under each order. They do not measure elapsed time. All 499 held probabilities are in the lowest or highest fifth. For the 210 high predictions, the mean predicted probability is .9955 and the shape-weighted observed fraction is .9909. Two high predictions fail. The largest float-to-byte shift was .00201 or less on the held shapes. Quantization changed no first or final selection on the test shapes and one in training.

| Internal subset | Eligible sites | Any legal | Original first | Free first | Signed first |
|---|---:|---:|---:|---:|---:|
| R028 B minor | 50 | 42 | 12 | 41 | 42 |
| R028 F minor | 70 | 50 | 21 | 50 | 50 |
| Shared R035 4/4 | 55 | 40 | 25 | 40 | 40 |
| Harpsichord | 86 | 67 | 29 | 66 | 67 |
| Organ | 89 | 65 | 29 | 65 | 65 |
| Major third | 99 | 59 | 35 | 58 | 59 |
| Minor third | 76 | 73 | 23 | 73 | 73 |
| Natural hold | 16 | 7 | 3 | 7 | 7 |
| Marked reservation | 159 | 125 | 55 | 124 | 125 |

Each section reuses the same observations. Differences by third reflect different opportunities, pitches and shapes. On natural holds, the fitted log loss .16449 is **worse** than the free-finger .11532. Other reversals include organ (.02751 against .02646) and Santamaria (.05583 against .04506). The three held shapes each favor the fitted model in aggregate. The small number of shapes and the simple competing rule make this weak evidence for a learned preference. The tests of single substitutions do not establish joint feasibility across several arrivals.

## Reproduction

Use the local R036 seal and existing exercise files. Collection uses three single-thread workers. The ignored teacher ledger stays under `local/round038/learning/`. Collection and fitting reproduce the sealed artifacts, so use the audit alone to validate an existing ledger without refitting.

```sh
.venv/bin/python -IB pretrain/round038/learning/collect.py
.venv/bin/python -IB pretrain/round038/learning/fit.py
.venv/bin/python -IB pretrain/round038/learning/audit.py
```

Only `rank38.py` and `rank38.json` are needed in the reader. Call `rank38.predict(p, g, role, direction, proposed)` before changing the original assignments. Supply three tuples of onset tick, release tick and MIDI pitch at 960 ticks per quarter. Set `quantized=False` for full precision. `controls38.py` and `controls38.json` provide the frozen comparisons offline. A route score never authorizes a move without the native validation.
