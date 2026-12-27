# Same keys, two requested attack patterns

**Four of 32 harpsichord readings played both timings at the same bass position.** The other 28 declined both. The six organ controls also declined both. All 38 ordinary readings matched R048 exactly. All 108 R049 stroke calls passed the independent checks, including the fixed negative and replay controls.

The clearest timing contrast in this panel was case 0. The first interval between attacks shortened from 62.7 ms to 30.2 ms and the second lengthened to 79.8 ms. Case 3 moved no attack more than 4.94 ms between the two timing options. The required 35 ms change is measured against ordinary playback for each option. **None of these four paired comparisons reached 35 ms between options.** These are MIDI clock differences, with no listener or playback judgment.

| Index | Key and event | Cell | Rise intervals, ms | Even intervals, ms | Largest shift from ordinary, rise / even, ms | Largest difference between arms, ms |
|---:|---|---:|---|---|---|---:|
| 0 | C, 6 | 3 | 30.21 / 79.78 | 62.74 / 62.74 | 77.46 / 92.95 | 32.53 |
| 3 | D minor, 0 | 7 | 60.03 / 69.90 | 62.50 / 62.50 | 129.93 / 124.99 | 4.93 |
| 14 | G minor, 5 | 8 | 81.72 / 49.74 | 63.06 / 62.17 | 55.96 / 37.30 | 18.65 |
| 24 | C minor V ground, 0 | 8 | 82.34 / 49.05 | 63.07 / 62.19 | 116.50 / 110.37 | 19.27 |

The three distinct observed cells matched independently reproduced draws from the R048 mass table. Rise widths were 109.99–131.45 ms. Even widths were 124.99–125.48 ms around R025's 125.261 ms target. The maximum individual interval error was 0.74 ms for rise and 0.46 ms for even. The sample is too small to assess the 12-cell frequency distribution. Index 14 started with an ordinary rising spread. The other three had compact attacks.

Every played case kept the same three fresh right-hand keys, their fingers, first attack and all releases. No bass, held contact, other event, registration, tempo or recorded obligation changed. Both timing options each retained all 38 written joins and the same 33 with ≥80 ms of continuous full support per side. Case 24 included two fully supported joins. All 125 binds and 36 literal right-hand motions persisted. One additional written terminal descent in ordinary case 30 releases A3 in the right hand at tick 30720 and sounds the target G3 in the left hand on that tick as a cadential octave. The right-hand-only count excludes this handoff. Both archives and stroke calls preserved it.

## Design and limits

The [plan](PLAN.md) and [panel](panel.json) locked 16 original bass designs outside the 144 previous interval shapes. Eight single statements each use two seeds. Eight repeating grounds pair V and v at the same seed and end on the tonic. Six organ inputs repeat selected harpsichord inputs. All use the ordinary player with no special study. The 76 main comparisons add only stroke mode rise or even, without selecting a slot. All 68 main declines preserved identical MIDI, fingering and performance records. No organ control got through the earlier grip and commitment filters to the instrument-specific guard.

The [control list](controls.json) was extracted from R048 before candidate inference. All 24 targeted calls declined unchanged. Four carried and four ornamented targets share two positions, giving six distinct single-statement sites. The other four targets cover first and second 763 approaches and 853 arrivals. Eight further calls repeated two single and two repeated readings per mode. They reproduced entire records exactly, including two successful calls on the same case 0. These controls share source readings with the main comparison.

## Reproduction

From the repo root with the sealed players and ZIPs available, run serially.

```sh
t=pretrain/round049/transfer
.venv/bin/python -IB "$t/design49.py"
.venv/bin/python -IB "$t/read49.py" round048/player-0a2d2d20a6ae
.venv/bin/python -IB "$t/controls49.py"
.venv/bin/python -IB "$t/read49.py" round049/player-cc01b511a8f3 4c25f98e68dcea8541d39d945cd259208ad9d27f935394ccc6cc0ce3a63f098a
.venv/bin/python -IB "$t/test49.py"
```

The driver verifies decoded MIDI against actions, assignments, physical constraints and the whole-reading judge. The independent comparison integrates the tempo map over emitted ticks, checks every original assignment with only the three relevant onset times unpinned, then requires the first time unchanged. It checks compact or rising source order, fresh contacts, release identity, minimum 32 ms overlap, 8 ms intervals, final onset within 240 ms of the bass, the R025 even width and the draw keyed by seed, event and 49051. [Results](results.json) summarize all arms. The [case ledger](cases.csv) includes declines and digests with zero-based indices. Full native records stay under local/round049/transfer.
