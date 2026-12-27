# Which dance instructions reach the hand?

For the final R033 player, see the [sealed audit](DELIVERY.md) and [cadence refusals](LIFTS.md). The earlier R031 comparison follows.

**Keep the three-way ornament choice unchanged for an isolated pulse-opening study.** In the stock R031 reader, changing the dance name changed the right hand in five of 28 completed continuo pairs. In every changed pair, the left hand and subsequent clock changed too. The 24 additional pairs across Couperin, Diruta and Santa María yielded identical notes under the two names. These are related generated exercises and seeds. The test measures delivery and interference. It gives no evidence of historical validity or perceptual recognition.

## Placement and naming

[Plan](PLAN.md) · [Measurements](results.json) · [Stock reader test](stock.py)

Quarter 78, two passes in C plus a tonic ending, harpsichord and default activity. The pilot seed was excluded. Of 208 unmodified requests, 196 passed MIDI, key coverage and fingering checks. MR09 declined all three names for the long grid at seed 33007 and the quarter grid at 33006 in both meters. No replacement draws.

| Grid | Meter | Name pair | Verified | Unspecified three-way gates | Slots with different logged entry probabilities in both MR05 arms | Changed upper hands |
|---|---|---|---:|---:|---:|---:|
| Long | 3/4 | Chaconne vs passacaille | 7 | 38 | 0 | 0 |
| Long | 6/8 | Sicilienne vs gigue | 7 | 38 | 0 | 0 |
| Quarters | 3/4 | Chaconne vs passacaille | 7 | 108 | 73 | 2 |
| Quarters | 6/8 | Sicilienne vs gigue | 7 | 106 | 82 | 3 |

The probability column counts slots present in both final MR05 logs. Once an earlier choice changes, the later offers may differ. The gates for the unspecified arm are a reference count. We replayed the common Gumbel draws for 1,246 head-1 and 286 head-2 logged choices across all stock requests. Every observed winner survived the five-decimal probability bounds. Repeated draws across requests are dependent.

* **Label.** `reader.round031` stores the raw request in `round024.style` but sends `priority.dance` to `legacy06.perform`. Passacaille, passacaglia, ciaccona, siciliana and siciliano become unspecified. Sicilienne, siciliene and chaconne are recognized case-insensitively, even inside strings like `notchaconne`. MR06 rejects a direct literal passacaille. Keep the raw title, canonical study label and legacy routing separate. Use exact aliases and the same neutral legacy style on both sides of a supported comparison.
* **Meter.** `play.perform` converts 3/4 and 6/8 to the same bar length. `priority_runtime.signature` preserves the explicit numerator and denominator. With unspecified style, 3/4 to 6/8 changed 14 of 14 MIDI digests but only four upper schedules. Integer 3 and explicit 3/4 reproduced identical MIDI for both test cases. Use decoded events and the actual written signature.
* **Placement.** `r023.placement.allocate` uses seed, activity, masks and optionally score ranks without the title. MR05 compares each planned rank to the same rank at **equal duration**, then MR06 floors the contribution to the optional ornament and adds a spacing allowance. On the long grid the recurring durations 3, 2, 1 each start at a unique beat. The style-by-position weight cancels under centering. Quarter notes cover several positions. MR09 uses the role model, and its editorial recent-answer adjustment distinguishes only sarabande and allemande among its named options.
* **School.** On the eight matched unspecified jobs per school, switching away from continuo changed every upper schedule. MR05 reached 88 of 88 three-way choices under continuo, zero of 82 under Couperin, zero of 74 under Diruta and zero of 64 under Santa María. The final `practice` families were neighbor and shake, pincé and tremblement, tremoletto and tremolo, and quiebro respectively. Other routes also play. A school cannot serve as an independent proxy for a dance.
* **Opportunity controls.** The two ornament-off pairs and the two partial-light pairs had identical MIDI within pair. Omitted slots had no logged gate. One of two organ pairs changed. On the long exercise the two triple exemplars produced identical schedules to each other on both seeds, despite changing both compared with `upper='meter'`. The 6/8 exemplar changed one of two. In `r025/bar25.estimate` the context path calls `dance25.predict` without a title. A nonempty `upper` request also changes eligibility for independent recovery and hand planning in `reader.py`. Match that setting in the control.

## What the entry gate actually controls

`voice14.Player.arrange` first samples free, plain or ornament. Free invokes older line generators. Among 218 free MR05 winners in the unspecified reference runs, 154 carried a family label, including 81 turnbacks. Ornament selects a candidate and route, still subject to replacement and withdrawal. One of 70 ornament winners ended as plain. In particular, `grace_runtime.replace` can rewrite `entry14`. Count the sampled winner and final contacts separately.

[Process-local diagnostic](tilt.py) · [Withdrawal replay](withdrawn.py) · [Retry counts](withdrawn.json)

The diagnostic adds one log-odds unit between plain and ornament on the first pulse and subtracts one on later pulses. The opposite arm reverses those signs. Free stays fixed in logits, with the same three Gumbel draws. These are arbitrary stress directions, never learned dance weights. Both diagnostics used the unspecified name, the same 16 quarter-grid requests and a zero sham. All shams reproduced stock MIDI, assignments and masks or the same refusal. Each sweep had 28 paired directional comparisons and four declined.

* The initial intersection of `bar25.free` and guarded `echo25._free` retained only ten of 214 logged three-way sites, all opening slots. No signed intervention changed a played note. The two meters reused the same five seed draws. At frozen exposure the expected number of sampled changes was .769 across both signs per meter, using the [common-draw calculation](../../round030/power/marginal.py).
* The exploratory `bar25.free` check alone retained 81 sites, 69 beside cadences and 38 with a held contact. Nine comparisons changed actual upper onsets, nine changed the clock and seven changed the left hand. Seven final logs contained a direct crossing, all beside cadences. Four of these preserved the earlier assignments including release times and clock through the target. At seed 33005 a four-attack turned run became a five-attack neighbor. At 33007 in 3/4 a six-attack turnback became a three-attack lean. The number of attacks counts all upper keys in that slot.
* At 33008 in 6/8 both directions yielded the same MIDI as each other and different MIDI from neutral. On unsuccessful passes the winner at slot 17 changed three times in one direction and four in the other. The final logs retained no slot 17 offer. Never attribute a changed digest solely to one accepted decision.

For isolated rhythm, use a verified free grip after natural lines have had their chance. `bar25.lead` can preempt the line generator. `bar25.project` operates on existing attacks later. Avoid stacking a second density adjustment on `bar25.adjust`. Check the final MIDI against the intended attack positions, and compare earlier contacts, fingering, left hand and the complete clock.

## Reproduce

Use the matching local R031 zip and unpacked directory pinned in [stock.py](stock.py). These scripts use one numerical thread. The detailed logs stay in ignored `local/round033/behavior`.

~~~sh
.venv/bin/python -IB pretrain/round033/behavior/stock.py
.venv/bin/python -IB pretrain/round033/behavior/tilt.py
.venv/bin/python -IB pretrain/round033/behavior/tilt.py --wide
.venv/bin/python -IB pretrain/round033/behavior/withdrawn.py
.venv/bin/python -IB pretrain/round033/behavior/report.py
~~~
