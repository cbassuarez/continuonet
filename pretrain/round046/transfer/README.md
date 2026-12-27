# Independent R046 transfer

**All 80 frozen requests played identically in R045 and R046.** The predecessor already met every required join and gesture destination here. Four calls used ordinary reservation and none reached the extended search. This panel establishes preservation and supplies no independent estimate of repair success.

Ten new bass patterns were checked against 102 previous interval sequences before either run. Each uses two prespecified seeds on both keyboards with V and v. Five patterns have eighth-note arrivals and five have longer arrivals. Half end on the local fifth and half close with a separate tonic. Two or three cycles yield 200 joins. No seed or reading was replaced.

| Result on each archive | Count |
| --- | ---: |
| Exact written bass slots, physical entrances and bounded releases | 1,408 / 1,408 |
| Complete joins, ranked and physically held | 200 / 200 |
| Inner returns / before tonic / terminal arrivals | 120 / 40 / 40 |
| Eighth-note arrivals with exact third sounding by one fifth | 104 / 104 |
| Literal turnaround / terminal motions | 60 / 19 |
| Prior gestures reaching the promised pitch in the assigned rank on time | 420 / 420 |
| Both full grips overlap the crossing note and bass for at least 80 ms | 175 / 200 |
| Every join reaches 80 ms in the reading | 58 / 80 |

No rejection, unresolved join, wrong register or broken prior was observed. The latest third at an eighth-note arrival began 87 ticks into its 480 ticks. Of 112 approaches with the pitch class required in the preceding chord, 110 had that exact octave in the guide and 51 carried a single note from before the 763 through the landing. None of the other 88 did. The 25 short overlaps were all on the approach, including 15 with no simultaneous interval. The report lists them separately from formal misses.

All 80 pairs matched MIDI, tempo, finger assignments, registration, bass, recorded right-hand actions, line evidence and cadence marks. Each produced 6,945 right-hand attacks, 908 positions with moving lines and 655 with a neighboring return. Turn choices at indices 46, 51 and 71 survived exactly, as did all 66 transfers. These are native measurements. No listening or deployment test was performed.

## Reproduction

Run from the repository root with the named zip files and extracted folders present under `local/round045` and `local/round046`. Both prior archives and R045 analysis utilities remain untouched. The ledger in `results.json` includes archive and script hashes, all paired denominators and an empty `remaining` list. The local comparison stores per-slot evidence.

```sh
t=pretrain/round046/transfer
.venv/bin/python -IB "$t/design46.py"
.venv/bin/python -IB "$t/read46.py"
.venv/bin/python -IB "$t/report46.py"
```
