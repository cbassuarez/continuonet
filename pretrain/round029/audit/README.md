# Independent split-reading audit

**Final seal [1d47a3183c3d](1d47a3183c3d.json) passed all 38 joins and all 42 retained-seventh checks.** Each of the 39 promised destinations sounded on the first incoming tick at the required voice rank. The 2,668 contacts already committed by the first jobs kept their absolute times, fingers and exchanges. Twelve returns added silence, with a maximum of 49 ms.

The [protocol](PLAN.md) uses 36 prior split exercises and two earlier page controls. Each archive reads the same requests both independently and with continuation. These are development cases. This audit contains no live browser or listening assessment. The [history audit](HISTORY.md) separately checks short jobs, pruning and malformed records.

## Comparison by archive

| Measure | Same seeds, no continuity | [Initial fab4aff88a7e](fab4aff88a7e.json) | [Revised 2f723e5bee43](2f723e5bee43.json) | [Final 1d47a3183c3d](1d47a3183c3d.json) |
|---|---:|---:|---:|---:|
| Passing both key and finger checks | 5 / 38 | 38 / 38 | 38 / 38 | 38 / 38 |
| Pairs with parallel perfect intervals in the boundary guides | 5 | 0 | 0 | 0 |
| Exact promised motions with rank and key evidence | 1 / 40 | 40 / 40 | 39 / 39 | 39 / 39 |
| Physical success with all pledges and no parallel motion | 2 / 38 | 38 / 38 | 38 / 38 | 38 / 38 |
| Retained sevenths held through the arrival at the same rank | 40 / 42 | 40 / 42 | 42 / 42 | 42 / 42 |
| Pairs passing physical, motion and written cadence checks | 2 / 38 | 36 / 38 | 38 / 38 | 38 / 38 |
| Sum of absolute semitone motion in three upper guides | 898 | 187 | 187 | 187 |
| Whole-keyboard pauses | 0 | 25 | 12 | 12 |
| Contacts / substitutions | 3,888 / 25 | 3,913 / 21 | 3,875 / 24 | 3,875 / 24 |

The revised and final per-case audit records agree. Their malformed-history results differ. The initial archive had 34 pairs with pledges, including seven bound diminutions. The revised and final seals have 33 pairs with pledges, with 30 cantizans, three tenorizans and six bound diminutions. All 33 cadence source keys released at the cut. The six bound sources released 28–32 ticks earlier. Reaching the intended next note does not establish uninterrupted legato.

## What happened to the three affected cadences

| Outgoing → incoming seed | Initial seal | Revised and final seals |
|---|---|---|
| 284711 → 285711 | A previously correct minor tie was lost. G5 ended at 5752 and G4 entered at 5773, on opposite sides of tick 5760. | The incoming reading holds G4 from tick 3840 to 11388 through the arrival. |
| 284708 → 285708 | The outgoing second statement had already lost the minor tie and both directed lines. | The first job prepares the correct lines before commitment. G3 spans ticks 11520–15360 in the retained performance, across the arrival at 13440. |
| 284704 → 285704 | The incoming reading restored the major tie and both lines. | The repair persists. G4 sounds from tick 4074 to 7516. |

The changed denominator comes from seed 284708. Before commitment, the first job chose a different ending to the outgoing statement. Its former bound diminution to C4 in rank 0 was absent from the new performance, so it issued no such promise. The retained right hand there has 47 contacts versus the reference's 62. This accounts for the decrease from 2,683 to 2,668 first-job contacts. No earlier promise was discarded during a later join.

## Emitted notes and positions

The audit compares source actions against decoded MIDI, checks the actual retained cuts, and reads the assigned fingers from each returned continuation record. It reconstructs the entire timeline independently, using two ticks per millisecond for the silence. It checks each attack, release and transfer at its exact clock position and runs the archived key scan and substitution verifier over the whole schedule, including earlier segments after pruning. It makes no calls to the joining solver outside the reader.

All final arrivals matched the decoded ledger's voice attribution. All 18 delayed upper support contacts across 12 incoming readings appeared at the pitches and onset ticks recorded by the planner. Both earlier page controls passed the written checks. The major control retained a 29 ms pause. The minor control replaced its former 23 ms pause with an upper E♭4 attack at tick 35 of the incoming reading. Neither control required a different seed.

## Changes inside the incoming statement

The first seal used 33 near-grip readings and five ordinary readings. The revised and final seals each used 32 near-grip readings, five ordinary readings and one reserve reading. Future replanning can propagate beyond the first two grips. The following counts compare the incoming performance with its own same-seed reference, excluding the boundary pause.

| Incoming difference | Initial | Revised | Final |
|---|---:|---:|---:|
| MIDI changed | 33 | 34 | 34 |
| Tempo map changed | 33 | 33 | 33 |
| Structural voicing changed beyond the first two grips | 24 | 24 | 24 |
| Written bass pitch or attack tick changed | 0 | 0 | 0 |
| Written bass release tick changed | 14 | 15 | 15 |
| Written bass finger changed | 12 | 16 | 16 |
| Written bass timing in seconds changed | 33 | 33 | 33 |
| Additional left-hand timing in seconds changed | 23 | 23 | 23 |
| Registration changed | 0 | 0 | 0 |

The major page control moves the G2 release from tick 6086 to 7667 while retaining its attack at 5760. The 1581-tick difference remains the largest written release change. In all three archives seed 285735 adds B3, MIDI 59, at ticks 7712–11479 in the left hand. These are new choices in the incoming reading. The source reader reported no internal unprepared motion, parallel motion or unresolved exact obligation.

## Reproduction

```sh
.venv/bin/python -IB pretrain/round029/audit/run.py local/round029/player-1d47a3183c3d
```

The script verifies the sealed directory and both original request files. It writes a digest-named summary here. Captured source evidence and the complete motion and clock readback live in the ignored local/round029/audit directory.
