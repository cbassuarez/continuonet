# Does a finger already on the seventh stay there?

[Plan](PLAN.md) · [Frozen panel](panel.json) · [Score checks](frozen.json) · [Results and failures](results.json)

**R039 completed all three written arrivals in 75 of 96 readings, up from 66.** Both sealed players returned verified MIDI on all 96 requests. The distinction is musical. A playable reading can still miss a written tie, a rank or the correct third at the arrival. All nine improvements had a depressed upper root before the faulty approach and covered five of twelve new bass designs. The other 87 calls kept the same MIDI and assignments. No ordinary reading or individual arrival lost its previous pass.

| Consecutive written opportunities before 763 | Readings | Correct R038 | Correct R039 | Correct arrivals R038 | Correct arrivals R039 |
|---|---:|---:|---:|---:|---:|
| Three | 32 | 23 | 24 | 85/96 | 86/96 |
| Two | 32 | 15 | 23 | 70/96 | 82/96 |
| None | 32 | 28 | 28 | 88/96 | 88/96 |
| All | 96 | 66 | 75 | 243/288 | 256/288 |

Only 15 of the 30 initially incomplete readings had an attack on the correct earlier key still down through the first fifth of the faulty approach, then released by the join. Nine of those 15 improved. The six that remained incomplete despite this timing opportunity were indices 4, 34, 35, 38, 39 and 73. The score condition gives a possible route. The chosen register, earlier fingering and subsequent harmony still matter. The four groups vary key, meter, school and pace together, and paired readings share a bass. This comparison cannot establish a preferred style or frequency.

## What changed

The corrected readings were indices 9, 13, 37, 61, 77, 82, 85, 86 and 87, counting from zero. All extended the second return at position 13. Eight had begun two positions before the approach. One had begun three earlier. Both C-minor examples continued G4 on finger 1 across A♭ to G with the minor third. Across the nine readings, two went to V and seven to v. Seven used the organ and two the harpsichord. The changes also corrected four subsequent arrivals before a separate finish. No terminal control gained or lost a pass.

The check independently found the one differing earlier attack by comparing both delivered schedules before reading its proof. Its earlier release was after the first fifth of the seventh, at or before the destination. The new release passed the first fifth of the destination. The same key stayed on the same finger with no transfer. All nine proof records matched. The 493 earlier right-hand assignments kept their fingers, onsets, transfers and every other release. All 203 left-hand assignments, the full clock, score, earlier voicings and registration agreed. All nine affected joins also sounded the three exact pitches at both one-fifth probes.

**The later music changes beyond that one release.** The nine changed performances had 940 right-hand attacks before and 851 after. Of those, 645 and 558 respectively carried an action label other than placement, spread or resolution. Three readings added an omission at approach 12. Sixteen subsequent contacts with matching pitch and onset changed finger. These counts describe the whole score, including later replanning. They do not measure the perceived quality of an ornament.

## Supplementary test of the existing restore request

After the ordinary comparison, [restore.py](restore.py) replayed only those nine gains with `answer='restore'`. [Four turns played](restore.json) across a single G-minor design. Indices 82, 86 and 87 answered at the extended key's arrival, position 13. Index 85 answered later, before the tonic at 20. Four existing line commitments and one unsuccessful finger search left five readings unchanged. The restored readings all kept the extended finger, key, release, early grips, motion, ties, left hand and time map.

Each successful gesture replaces one contact with three, bringing the total from 851 to 859. That closes eight of the 89 missing attacks by count. The other 81 remain absent from the total. No equivalence to the original gestures or preference for these replacements has been established.

## Limits and checks

Twenty-one readings still failed, accounting for 32 arrivals. Overlapping faults comprise 24 missing ties, 18 wrong ranks, 16 cases of insufficient moving-part coverage and three incorrect early thirds. The report retains each index, location, fault and the ordinary planner's recorded offer refusals. These messages describe normal offers. They do not identify every internal reason a later rescue may have declined.

[Capture](capture.py) checks both archive and file hashes in separate native processes. It calls the ordinary reader at the written seed and requires the key scan, assignment verification, MR09 ledger and decoded notes to agree with actual actions and assignments. [Paired inspection](audit39.py) derives the expected local root from the key and uses directed semitone steps at the written ranks, a literal crossing on the same MIDI pitch, bass attacks, at least one fifth of each side for both moving pitches, and the requested third without its opposite at the early probe. The whole-reading verdict matched the native complete check in both arms. Simultaneous full grips at the probe are a separate diagnostic. They gained six approach probes and eight arrival probes with no losses.

## Reproduce

With the two sealed archives and extracted players present, run these commands from the repository root.

~~~sh
D=pretrain/round039/transfer
.venv/bin/python -IB "$D/freeze.py"
.venv/bin/python -IB "$D/capture.py"
.venv/bin/python -IB "$D/audit39.py"
.venv/bin/python -IB "$D/counts.py"
.venv/bin/python -IB "$D/restore.py"
~~~

Replays use at most three single-thread workers. Detailed records stay in `local/round039/transfer/`. Repeating the freeze and capture checks byte equality against existing files.
