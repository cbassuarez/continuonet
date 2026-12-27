# R045 held transfer on ordinary grounds

**Eight new turns in eight performances.** All eight occur on the 214 joins that already met the written obligations in R042. Five are inner returns and three precede a separate tonic finish. None is on the 19 joins corrected by R044 or the 48 terminal arrivals. The 12 original lines × 2 seeds × 2 keyboards × V/v give 96 requests, with 240 joins and 1,768 bass positions. R042 and R044 evidence was sealed before the R045 archive was supplied.

| Native measure | R042 | R044 | R045 |
| --- | ---: | ---: | ---: |
| Physically verified performances | 96 | 96 | 96 |
| All written joins correct | 83 | 93 | 93 |
| Correct joins / literal ties | 214 / 222 | 233 / 238 | 233 / 238 |
| Original marked outgoing motions | 95 | 95 | 95 |
| Correct joins with 80 ms full support on both sides | 193 | 211 | 211 |
| Every join reaches 80 ms in a performance | 65 | 74 | 74 |
| Right-hand attacks across whole passages | 8,423 | 8,361 | 8,377 |
| Moving positions across whole passages | 1,091 | 1,074 | 1,082 |
| Positions with a neighbor return | 741 | 732 | 740 |
| Attacks at the 240 V/v arrivals | 688 | 619 | 635 |
| Moving arrival positions | 48 | 32 | 40 |
| Arrival positions with a neighbor return | 35 | 25 | 33 |
| Individual neighbor returns at arrivals | 61 | 46 | 54 |

Every motion was checked against a declared rank and its actual key release and attack. Every moving line requires distinct and non-overlapping consecutive strikes assigned unambiguously to that rank. A neighbor return has three such strikes with the middle pitch one or two semitones away. Non-basic labels, off-grip pitches, timing, register and the paired slot and whole-passage counts are separate in the full results. All strikes were attributable.

## What changed from R044

Each changed performance replaces just one host with three strikes in the same time bounds. Six span the original excerpt's exact interior ticks. Two shift the three-note shape together. All preserve exact pitches, principal degree, auxiliary duration and both internal gaps in ticks and milliseconds. The first and last principal durations adapt to the new grip. No unrelated action, key interval, finger transfer, assignment, held seventh, clock, registration, bass or marked motion changed. The other 88 performances retained exact MIDI, assignments and actions.

| Index | Key, meter | Keyboard | V/v | Slot | Pitches | Host → fingers | Shift in ticks |
| ---: | --- | --- | --- | ---: | --- | --- | ---: |
| 5 | Cm 4/4 | Harpsichord | v | 11 | 70 72 70 | 3 → 343 | 0 |
| 7 | Cm 4/4 | Organ | v | 5 | 74 75 74 | 5 → 343 | 0 |
| 19 | Bm 4/4 | Organ | v | 23 | 61 62 61 | 1 → 121 | +19 |
| 33 | Em 3/4 | Harpsichord | v | 7 | 66 67 66 | 2 → 132 | +224 |
| 38 | Em 3/4 | Organ | V | 7 | 66 67 66 | 3 → 343 | 0 |
| 61 | Cm 6/8 | Harpsichord | v | 13 | 70 68 70 | 4 → 434 | 0 |
| 84 | Em 2/4 | Harpsichord | V | 6 | 78 79 78 | 4 → 454 | 0 |
| 93 | Am 2/4 | Harpsichord | v | 7 | 79 77 79 | 4 → 434 | 0 |

The supplementary witness recovers seven source lines from the original R044 draft before reservation. Those complete replays reproduced the frozen R044 MIDI and fingers. Index 93 uses the earlier R042 performance. Seven excerpts came from longer lines with four to nine strikes. Only index 93 preserves the complete three-strike line. At 5 and 38 the same harmonic degree moves to a different rank. At 7 the outgoing finger changes and the original finger cannot ascend by adjacency. These observations alone cannot assign an effect to the learned ordering of legal fingerings.

No call was declined. R044 and R045 share seven failed joins across indices 8, 22 and 64, with five rank and coverage misses, two missing literal ties and two incorrect third probes. Causes overlap. Simultaneous evidence requires a single crossing key to sound with full grips and literal bass for 80 ms on each side. The threshold results stayed exactly the same per join, even though complete grip durations changed. Index 61 still has only 11.514 ms of full approach support. No human or browser acceptance is implied.

## Reproduce

Run from the repository root with extracted players and matching archives. The first pass runs the two prior readers. The final two commands verify donors on the changed readings only. No filtered subset enters the primary comparison.

```sh
t=pretrain/round045/transfer
p=local/round045/player-6dd3c984d187
.venv/bin/python -IB "$t/design.py"
.venv/bin/python -IB "$t/read45.py"
.venv/bin/python -IB "$t/measure.py"
.venv/bin/python -IB "$t/pairs.py"
shasum -a 256 -c "$t/baseline.sha256"
.venv/bin/python -IB "$t/read45.py" "$p" 84285b9549e36048c94be14ba5810b7a326161519a8fa328bda4c99ffff861e4
.venv/bin/python -IB "$t/measure.py" "$p"
.venv/bin/python -IB "$t/pairs.py" "$p"
.venv/bin/python -IB "$t/donor45.py"
.venv/bin/python -IB "$t/attest45.py"
```
