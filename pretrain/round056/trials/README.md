# R056 on the 318 directed requests

**318 verified schedules, 63 changed MIDI and finger plans.** The 128 written 763–853 joins use the correct crossing key and moving ranks. The same 87 joins have both full harmonies for at least 80 ms. No side loses support below its prior duration capped at 80 ms. The remaining 41 still have a shorter or absent overlap. The 24 streaming handoffs and all incoming commitments are unchanged.

[Paired results](results.json) · [Targeted comparisons](attribution.json) · [R055 reference](../../round055/trials/README.md) · [Original locked design](../../round054/trials/PLAN.md)

| Meter | Requests | Changed MIDI | Changed clocks | Net upper strikes |
|---|---:|---:|---:|---:|
| 3/4 | 106 | 28 | 0 | −44 |
| 4/4 | 106 | 0 | 0 | 0 |
| 6/8 | 106 | 35 | 27 | −61 |

No written bass, bass attack tick or registration changed. Lower contacts changed in 12 readings, eight with a change to the additional left-hand layer at index 18 and four with different bass releases at 21. Nine ordinary readings changed, with 17 fewer upper attacks in total. The 318 requests reuse 12 lines, instruments and treatment arms.

## Which decision changed?

The [secondary replay](isolate.py) selected all 68 calls with a tracked difference, including five whose plain reference changed but whose realized music matched. Run these 68 and the two required incoming plain hands on the pinned initial grid, initial pulse and final grid archives. Compare MIDI, fingers and status jointly. The comparisons concern these changes only.

* **Resolution edits, 36.** Both initial builds matched R055. The final grid and pulse builds agree. Indices 4 and 5 gain 28 B3–C4 leading motions. In eight return readings at 20 and 21, the old A4–G4 tenor motion in rank 1 gives way to F♯4–G4 in rank 0. The final grip changes from MIDI 58/67/70 to 67/70/74. This is a change of cadential role between versions. Within R056 all 334 marked motions sound exactly. R055 verified 306. The three formerly successful combined endings at 5 single and 20/21 returning now decline with no closing gesture.
* **Shared grid changes, 22.** At 18 and 19 single, 20 and 21 whole, all four R056 builds agree. At 18 the neighbor and flourish can now preserve earlier fingers and play. Four treatments of 20 whole replace the old slot 9 target C4 with G3 at tick 23040 before committing the new reading. Every current bind lands, 428 in R056 versus 424 in R055.
* **Further change with pulse weights, five.** The harpsichord at 22 single in plain, neighbor, flourish, combined and spread differs between the final grid and pulse builds. Both grid builds agree, and both pulse builds agree. All five already changed relative to R055 with the bare grid. All five treatments share one source.

There are 150 played interventions, 101 unchanged declines, 42 plain controls and 25 unmodified readings. Five status changes collectively cost 41 of the 105 lost upper strikes. The 92 rolls retain 67 actual binds. Compared with their own plain controls, 34 of 115 earlier bind destinations were no longer struck at the same tick, all within or directly after the reworked span. None outside that region was lost. The inherited driver's 23 provisional spread warnings reflect a three-fresh-key assumption. The paired audit checked locked, held and free keys separately and verified all 29 spreads.

## Reproduce

The [capture](capture.py) verifies the R056 archive, parent digest, unpacked files and saved R055 capture. The original driver checks MIDI, substitutions, key reuse, measured history and the returned hand. The [audit](verify56.py) verifies the earlier summary, measures both sides of each retained join using the actual crossing contact, and compares all 2,284 retained boundaries plus the 24 stream cuts. Compressed per-request evidence remains in `local/round056/trials/`. No listening, site or deployment test is implied.

~~~sh
D=pretrain/round056/trials
.venv/bin/python -IB "$D/capture.py"
.venv/bin/python -IB "$D/verify56.py"
for arm in bare early grid report
do
    .venv/bin/python -IB "$D/isolate.py" "$arm"
done
~~~
