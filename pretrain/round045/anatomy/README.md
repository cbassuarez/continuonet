# Where the upper motion went

**The reservation silences the moving voices as well as protecting the seventh.** On the six changed performances from the original R044 unseen panel, 72 of the 82 net lost attacks occur on the dominant arrival itself. Sixty-four are extra attacks within a rank. Of these, 58 belong to the moving third or fifth. The other eight lost arrival attacks are initial strikes on ranks that no longer enter afresh.

[Plan](PLAN.md) · [Grouped counts](results.json) · [Static test](FIXED_PLAN.md) · [Physical outcomes](fixed.json)

## Same seeds, three sealed readers

The R044 unseen panel and older R043 transfer panel are both exposed here. Of 128 calls, 113 retained R042 MIDI and assignments. Replaying the 15 changed requests through R042, R043 and R044 gave 45 exact matches to captured MIDI, structure, tempo and fingering. These requests cover only two of eight unseen designs and four of twelve transfer designs. All comparisons below use these **changed calls only**.

A group consists of two or more actual upper attacks assigned to one rank in one written position. Count one initial attack per occupied rank and call each additional attack an extra. A late extension across a boundary counts only once. This measures motion, including divisions, broken chords and two-note pairs. It does not assign a historical ornament from a contour. Ordered pitches and onset ticks reconcile exactly with the native strike ranks, and the final releases come from the emitted rows. The table shows attacks followed by groups in parentheses.

| Original unseen panel | R042 | R043 | R044 | Same R042 group on R044 |
|---|---:|---:|---:|---:|
| Before first approach | 194 (36) | 194 (36) | 194 (36) | 36 |
| Approach 763 | 102 (19) | 111 (20) | 98 (17) | 4 |
| Arrival 853 | 108 (22) | 36 (0) | 36 (0) | 0 |
| First chord after arrival | 80 (14) | 76 (7) | 71 (10) | 6 |
| Other later chords | 424 (88) | 407 (83) | 427 (87) | 46 |
| Total | 908 (179) | 824 (146) | 826 (150) | 92 |

| Transfer panel | R042 | R043 | R044 | Same R042 group on R044 |
|---|---:|---:|---:|---:|
| Before first approach | 386 (69) | 386 (69) | 386 (69) | 69 |
| Approach 763 | 68 (13) | 92 (16) | 99 (15) | 4 |
| Arrival 853 | 115 (20) | 48 (2) | 46 (1) | 0 |
| First chord after arrival | 85 (14) | 77 (10) | 77 (10) | 5 |
| Other later chords | 460 (94) | 467 (92) | 454 (92) | 59 |
| Total | 1,114 (209) | 1,070 (189) | 1,062 (187) | 137 |

“Same” requires the same slot, rank and complete ordered pitches, allowing timing changes. The unseen later chords gain three net attacks across 40 losses and 43 gains in per-slot counts. Only 46 of 88 earlier groups retain the same rank and pitches. The transfer approaches gain 31 attacks, with only 4 of 13 groups retained. The net count alone conceals substantial rephrasing.

## Why 853 changes

In the sealed R044 source, `r029/join29.py:399,430–432` passes the complete set of required sevenths to the rehearsal. `r028/ground28.py:reserve` adds the same pitch to leave and carry. In `play.py:103–117` any carry makes the guarded slot quiet, clears its strand and selects hold. `voice14.py:95–102` bypasses the optional entry draw. The chain passes through `voice12.py:342–346` to `voice11.py:231–240,490–493`, which declines decoration and support on a carried arrival. The separate cadence projection can still contribute in `voice12.py:139`.

* All 40 R044 arrivals have reservation markers and a single physical crossing root. Only two are explicitly omitted. Thirty-nine have just two basic attacks. Transfer 34/10 plays a separate closing neighbor on the third. R042 placed its neighbor on the fifth. The R043 search already accounts for all 72 lost unseen arrival attacks and 67 of the 69 transfer losses. R044's backward step adds two attacks overall on the unseen replacements.
* Fourteen of 18 unseen arrivals keep their grip, including 56 of the 72 lost attacks. Nineteen of 22 transfer arrivals keep their grip, accounting for 57 of 69 lost attacks. Fifteen and twenty, respectively, keep all lower contacts and fingers starting in that slot. Changing voicing alone cannot explain the concentration.
* The four unseen joins that already passed in R042 lose 11 extra attacks. The nine already correct transfer joins lose 26 extras. All thirteen keep the earlier grip. A natural tie is compatible with an animated moving voice. An explicit reservation has a different effect on the optional gates.
* The 22 earlier unseen groups have at least three strikes each. Fourteen start or end away from the principal, four close with leaps and four close stepwise. Eight are labelled strand. The transfer panel has four pairs and sixteen longer groups. Ten close stepwise, including one on the root. In both panels combined, 73 extras lie on the fifth, 35 on the third and 19 on the root. Rank reconstruction can redistribute notes of one planned gesture. These are played rank groups, not independent training labels.

## Which exact figures fit?

The [fixed screen](fixed.py) keeps every other R044 contact, finger and substitution. It uses R042 pitches, all internal tick boundaries and the R044 principal's outer onset and release. Thus the outer durations can change. Tempo is always R044. The screen protects the first fifth, 150 ms settled and 100 ms returned in exact wall time, the crossing root and other support through the return, chord spelling, key timing, span and assigned destination. Earlier-bound, omitted and busy positions are excluded. These are conservative screen choices. No new player call, key shortening, motif search or change to the solver is part of this test.

Of 42 earlier groups, eight first fail because they use the held root. Twenty-one others are pairs, open or leaping. Two have a changed grip, five have a prior obligation, one is omitted, one busy and one has a tied or substituted host. Three reach the static hand test.

* Transfer 17/21 fits G4–F4–G4 on fingers 3–2–3, leaving 427 ms of settled support and 511 ms of final principal. The original single G4 had finger 2, so no route keeps that finger at both ends. Every other assigned finger stays fixed. This is a physical witness only.
* Unseen 6/26 and 7/26 both already passed the seventh test in R042. The new held G4 takes finger 2, leaving only the thumb below for a D4 figure. Neither the source fingers nor any strictly adjacent path works. As a **separate post hoc diagnostic**, changing only the sustained finger also finds no adjacent solution. With all right-hand fingers freed but the same pitches, timing and left fingers, native solve and verify find one witness for 7/26. It changes two other fingers, one starting in the prior chord at tick 42240, and uses repeated fingers on the figure. It fails the strict screen. Case 6/26 still has no solver witness.

**Recommendation.** First test preserving an already successful join and its sounding groups before reserving every seventh. For a necessary repair, decide the held finger while planning the approach and distinguish the other two ranks. The fifth accounts for the most displaced activity. A closed one-step neighbor can recover only a small subset. Keep any reinforcement on the actual sounded motif, and separately evaluate delayed thirds, earlier cadence commitments, hand changes and later rephrasing. The static test gives no guarantee that a whole performance can carry the changes.

## Reproduce

Run from the repository root with the same three extracted archives, zip files and frozen ledgers. The first command uses one process, replacing its interpreter between versions to isolate imports. It writes local labels only. The other commands recompute the contact and static hand evidence.

```sh
.venv/bin/python -IB pretrain/round045/anatomy/capture.py
.venv/bin/python -IB pretrain/round045/anatomy/anatomy.py
.venv/bin/python -IB pretrain/round045/anatomy/fixed.py
```

The ignored `local/round045/anatomy/slots.json` contains 395 positions. `fixed.json` there includes every screened group and first refusal. Slot indices are zero based. No fresh R045 material enters this study.
