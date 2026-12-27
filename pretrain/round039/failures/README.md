# Why the thirteen readings failed

R038 replayed all thirteen documented incomplete readings exactly. Sixteen of 32 joins failed a contact or rank test. The native detector flagged exactly these joins. Fourteen lacked the literal common key, ten missed a prescribed register or motion, three had insufficient moving-key coverage, and one missed the early third. A join can fail several checks.

All 546 reservation calls across repeated attempts produced the intended grip. All 36 resulting proposals (34 distinct MIDI digests) passed the join tests and kept the clock. **Every one failed the earlier-action comparison at both native cutoffs.** None reached the constrained finger search in those 72 proofs. The obstacle was preserving commitments, even where the affected action was still sounding. The table uses zero-based slots and describes the first mismatch remaining at the R036 limit.

| Panel indices | First difference | Faulty approach | Latest passing earlier boundary tested |
|---|---|---|---|
| 12 | Shorter F4 from slot 12 | 14 | 12 |
| 34, 38 | Different upper contacts from 3 | 6 | 2. The witness fails at 3 |
| 42 | Different upper contacts from 6 | 12 | 6, in the previous statement |
| 49 | Different upper contacts from 10 | 14 | 10 |
| 56, 57, 60, 61 | Longer held B3 from 3 | 6 | 3 |
| 62 | Longer B4 from 3, already held across the join | 6 | 3 |
| 82, 83 | Longer D4 from 4 | 6 | 4 |
| 92 | Last left-hand G3 octave missing at 16 | 6 | None, even from the start |

The bound rechecks unchanged failed offers, shifting the hypothetical commitment boundary only. It reaches 33/36 proposals and 12/13 readings, 11 in the same statement. This uses foreknowledge of differences. The promising smaller intervention is to continue an already sounding key on its original finger in six readings. Case 62 already tied through the join, so a longer release there would solve a different problem.

In case 92 the same width draw of 0.713920 crossed a changed final-octave probability, from 0.733445 to 0.681358–0.683121. The terminal upper grip stayed the same. Adding only the original G3 to a disposable contact table passed the keyboard and complete-join tests and permitted a constrained fingering for one of three offers at the approach, all three one slot earlier. This is a physical diagnostic only. No player generated that combined reading.

## Replay

Run in order from the repository root, one interpreter at a time. The harness checks sealed files and archived observations, writes detailed traces under ignored local/round039/failures, then reduces them to [results.json](results.json). The isolated octave follow-up reruns only case 92.

```sh
.venv/bin/python -IB pretrain/round039/failures/trace39.py
.venv/bin/python -IB pretrain/round039/failures/octave.py
.venv/bin/python -IB pretrain/round039/failures/report.py
```
