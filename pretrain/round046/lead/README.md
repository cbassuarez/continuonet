# Planning the grip before a retained seventh

This is an exposed regression test. It uses all 17 R040 exercises on which R044 rehearsed a fresh complete request. The comparison is between the original R044 and an isolated copy with the R046 helper. The shared build and broader validation are separate. No transfer examples, training or listening judgments enter this test.

## What changed

The player exhausts the old reservation modes first. A candidate must keep each original, physically played direction in its original rank with its source released and destination struck exactly at the seam. Each gesture in the new performance that promises the next rank and pitch must deliver both that structural voice and the actual attack. A prior gesture can choose a different promise before the score plays.

Only after those attempts fail does one more pass run. A backward target already discovered by R044 lets the preceding gesture see its destination before it promises an arrival. If the sole conflict is a parallel entering the 763, one earlier inversion can change within the graph. Candidates preserve pitch-class multiplicities, valid transitions, existing entries, carries, earlier releases, directed marks and required resolutions. Shared keys and then rank motion determine search order. The ordinary player still chooses timing, attacks, releases and fingers. On a pinned eighth-note arrival an already reserved common tone permits an additional entry obligation for the third.

[install.py](install.py) contains the exact source edits. Call `apply(player,edit)` on the unsealed tree to copy [lead46.py](lead46.py) to `r046/`. In `voice15.Player.prepare` the old method runs in full, including all early returns, before `lead46.prepare`. In `ground28.schedule` the helper runs immediately after the native reserve call, with the reference performance present. In `join29.linked` the extra traversal runs inside a request-local context scoped to the attempt. The check follows the R044 lost-direction retry and is repeated for any R045 decorated result. The extra traversal marks `rehearsal43.lead46` only when used and also tags failed attempts.

## What the hands played

[Original](original.json) and [private replay](staged.json) agree exactly on the MIDI and assigned contacts of all nine valid prior successes. Six unresolved jobs recovered all twelve missed joins. Two prior successes had a physically struck G4 in the wrong structural rank on slot 12. The new readings avoid promising that rank. Across all 17 jobs, 44 of 44 written joins passed, all 26 previously physical directions remained, and 101 of 101 new binds landed correctly. Earlier performances had 113 binds including two wrong ranks. Total attacks fell from 2,001 to 1,976.

| R040 case | Joins | Physical marks | New binds | Clock and lower assignments retained | Attacks before → after |
|---|---:|---:|---:|---|---:|
| 10 | 3 | 2 | 5 | Yes | 136 → 138 |
| 14 | 3 | 2 | 4 | Yes | 136 → 129 |
| 41 | 3 | 1 | 6 | Yes | 124 → 116 |
| 44 | 3 | 3 | 7 | Yes | 130 → 127 |
| 47 | 3 | 2 | 5 | Yes | 122 → 126 |
| 77 | 2 | 1 | 7 | Yes | 107 → 100 |
| 120 | 2 | 2 | 4 | No | 99 → 94 |
| 124 | 2 | 2 | 5 | Yes | 93 → 92 |

Case 41 moved an automatic omission from 11 to 16. Case 120 changed the clock and lower assignments. These are fresh readings, with no prior playback commitment. Case 74 still contains a symbolic tenorizans without an exact destination attack at tick 23,040. It counts separately from the physically played directions.

The [first private experiment](eager.json) ran the planner on the initial R044 retry. It matched the earlier six-case proof, but altered valid case 102. Deferring the extra pass kept 102 identical and let 10 and 14 use the missed directions found on their earlier attempts to solve with the original clock and lower hands. This revision followed observation on the same exposed set.

## Isolation and reproduction

The [cancellation test](after.json) interrupted a live extra pass on case 41. The original method and all three context flags were restored. The explicit cadence study, four-event preview and `anticipate=False` reading matched [the original controls](before.json), including the preview token digest. A whole `continuation={}` request then reproduced the ordinary solution and its exact assigned contacts appeared in the retained history. Separate mutations to a promised rank, attack tick, directed rank, release tick and recorded marks all raised a refusal.

Run from the repository root with the local R044 archive and its earlier analysis records. The private copy stays under `local/round046/lead/`. Tests read the installed player from its own directory and verify the source manifest. Each delivered result is checked against decoded MIDI, key overlap, the substitution and finger verifier and MR09. The commands reproduce the final comparison and controls. The exploratory eager snapshot is retained as a record of the earlier implementation.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round046/lead
P=local/round044/player-c54b40fc27ad
S=$(.venv/bin/python -IB "$D/install.py")
.venv/bin/python -IB "$D/probe.py" "$P" original
.venv/bin/python -IB "$D/probe.py" "$S" staged
.venv/bin/python -IB "$D/compare.py"
.venv/bin/python -IB "$D/isolation.py" "$P" before
.venv/bin/python -IB "$D/isolation.py" "$S" after
```
