# Does the repaired join keep the original hand?

Yes for six of the thirteen previously incomplete readings. The other seven declined and retained their entire R038 performances, including the two actual earlier finger transfers in case 62. Only model and evidence tags changed in those seven. Failures across the 32 monitored written joins fell from 16 to 10. These are exposed cases chosen for prior failures, so the fraction does not estimate general coverage.

| Panel indices | Key continued on thumb | Old gap to the join | Extra duration | All left contacts | Earlier upper contacts |
|---|---|---|---|---:|---:|
| 56, 57 | B3 from slot 3 | 163 ms | 1.40–1.45 s | 34 | 56 |
| 60, 61 | B3 from slot 3 | 61 ms | 1.41–1.46 s | 36 | 54 |
| 82, 83 | D4 from slot 4 | 50 ms | 2.48–2.49 s | 48 | 66 |

Each repaired join is slot 7. Every earlier right-hand attack, identity and finger before approach slot 6 stayed exact. Each reading lengthened only the indicated release among those earlier contacts. All left-hand actions and finger assignments throughout the performance, the earlier score, registration and tempo matched. The six repairs contained no earlier finger transfers. The complete pitch-to-frequency maps matched the keys used. In case 82 the later right hand stopped using MIDI 82 and its tuning entry disappeared with it.

The single-release restriction applies to the protected prefix. From the approach onward the right hand was free to respond. Comparing exact right-hand onset, pitch and release tuples in that suffix yields 33–53 removed and 30–44 added per reading, counting even small timing changes. In cases 82 and 83 the explicitly omitted slot 6 stayed omitted. All resulting literal joins, movement coverage, native action and physical checks passed.

On disposable copies, the independent comparison and the native pair of hold checks each rejected **54/54** challenges. Every repair faced a source key released before the approach, a shortened host, a shortened unrelated earlier release, a wrong earlier finger, an invented host or other transfer, a shorter last left contact, a pitch-identity swap and an earlier onset shifted by one tick. These negatives exercise the comparisons directly before checking the stored digest. They are synthetic diagnostics. They do not establish a successful extension while another real earlier finger transfer is present.

## Reproduce

From the repository root, run the captures serially in separate interpreters. The harness pins the player archives and original 13 references, checks reader evidence and records the ordinary outputs under ignored local/round039/guard. The independent comparison reconstructs the first failing approach, joins, literal key durations, identities and assignments before comparing its result with the native helpers. See [results.json](results.json) for all cases including declines, suffix and score changes.

```sh
.venv/bin/python -IB pretrain/round039/guard/capture.py 38
.venv/bin/python -IB pretrain/round039/guard/capture.py 39
.venv/bin/python -IB pretrain/round039/guard/guard.py
```
