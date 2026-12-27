# An explicit ornament now starts from the performance already chosen

R053 archive `6dcb41c88097` passed the [R052 diagnostic](../cadence/README.md) with unchanged cases and seeds. All 19 ordinary readings and four earlier comparisons kept their recorded MIDI and diagnostic results. Each of 34 numeric requests now names the correct ordinary MIDI in its reference. **All 11 additions changed exactly one upper contact into three. All 23 declines preserved the MIDI and every assignment.** The 22 earlier requests with the correct reference retained the same MIDI and decision. The [12 corrected requests](changes.json) account for all differences.

| C minor | R052 | R053 |
|---|---:|---:|
| Verified written joins | 28 | 28 |
| Already active on arrival | 5 | 5 |
| Numeric requests marked played | 15 | 11 |
| Isolated additions to the ordinary reading | 7 | 11 |
| Declines changing the performance | 4 | 0 |
| Requests changing contacts outside the requested chord | 10 | 0 |
| Requests changing earlier contacts | 6 | 0 |

Each of the four former successes now declined targets a position where the ordinary reading already supplied activity. The 11 isolated additions are nine returns and two approaches to a separate ending. They preserve the principal's first attack, final release and finger, all other contacts, left hand, registration and MIDI clock. Four of the 20 interior positions had neither an automatic figure nor a successful numeric option. All eight terminals stay plain on arrival. Six E-minor iv–V controls still decline unchanged. This selected set measures the mechanics of keeping or adding a figure. It provides no evidence of a preference for richer ornamentation.

[Individual records](results.json) · [Counts](summary.json) · [Direct comparison](compare.py) · [Ordering change](../ordering.py)

## Actual streamed hands

The [continuation test](hands.py) checks 14 more calls using R038 indices 10 and 15. Both are C-minor grounds at seed 38183. Each route starts with a plain control. At a cut after 16 events `answer=15` plays on both keyboards. The separate `answer='restore'` finds event 15 on harpsichord and 7 on organ. The organ handoffs differ by design.

For each keyboard the test serializes the actual outgoing hand from the numeric call, then supplies it to the next ordinary call and each requested variation. With eight more events committed, `answer=7` and restoration both play at 7 and deliver identical tokens. The earlier hand remains intact. The harpsichord retains a 48 ms pause and organ retains zero. Requesting 15 now targets a preview. Both declines preserve the whole ordinary join, including its measured history.

The [saved results](hands.json) cover eight offered figures and two rejected previews. A separate reconstruction checks actual clipped contacts, tempo, key audit, finger assignments and transfers across the boundary. The observed rhythm and activity are derived again from those contacts, allowing half a unit of the new 36-bit fractional timing grid plus numerical tolerance. In each success just the corresponding measured history row changed. No browser or listening check was performed here.

## Reproduce

Run from the repository root with the sealed R053 player and the inputs for the earlier replay. Each command uses one process. The first two reuse the R052 test and its results without writing to that directory.

```sh
.venv/bin/python -IB pretrain/round053/answer/run.py
.venv/bin/python -IB pretrain/round053/answer/compare.py
.venv/bin/python -IB pretrain/round053/answer/hands.py
```
