# Regression on the R043 panel

**R044 restored all six original motions lost in R043 and kept all 240 written joins.** These four cases motivated the correction. This is a replay of 96 exposed requests on 12 bass designs. It gives no fresh estimate of generalization or listener preference.

| Native evidence | R042 | R043 | R044 c54b40fc27ad |
| --- | ---: | ---: | ---: |
| Physically verified whole readings | 96 | 96 | 96 |
| All written joins correct in a reading | 87 | 96 | 96 |
| Correct joins out of 240 | 227 | 240 | 240 |
| Actual retained ties at required pitch | 234 | 240 | 240 |
| Marked internal / turnaround / terminal motions | 16 / 62 / 38 | 16 / 61 / 35 | 16 / 62 / 38 |
| Exact R042 motions retained | 116 | 110 | 116 |
| Correct joins with 80 ms full support on both sides | 205 | 215 | 215 |
| Readings meeting 80 ms at every join | 71 | 77 | 77 |
| Right-hand attacks | 10,860 | 10,816 | 10,808 |

Every compared mark has the same declared rank and pitches as the corresponding voicings, with the original pitch releasing and its target starting on the actual seam. R043 lost six R042 marks and added two different ones. R044 matched the full R042 set including all 100 marked motions out of retained joins. Case 59 still lacks the upper MIDI 70 at the one-fifth probe of the last tonic on all three builds.

## Only four performances differ from R043

| Index | Motions restored | Upper attacks before / after | Earlier assignments changed | Clock and bass unchanged throughout |
| ---: | ---: | ---: | ---: | --- |
| 72 | 1 | 91 / 93 | 1 | No |
| 74 | 1 | 101 / 102 | 3 | Yes |
| 90 | 1 | 140 / 138 | 5 | Yes |
| 92 | 3 | 135 / 126 | 0 | Yes |

At case 74 the new B♭ approach [67,69,74] reaches [64,69,73] over A then [65,69,74] over D. MIDI 73 resolves to 74 at tick 19200. All four preserve the prior attack times and pitches and the clock before the first affected 763. Prior releases or finger assignments do change. Case 72 shortens a note ending after the approach starts. Case 74 changes two releases, including a 12-tick extension to the boundary, and reassigns two fingers. Case 90 changes five finger assignments. Case 92 preserves the complete prefix. These are whole readings planned before playback.

On those four readings the 467→459 right-hand attacks represent 129 removed and 121 added by exact tick and pitch. Including release yields 148 removed and 140 added. All ten crossing pitches survive with four identical assignments, five changes of boundary and one finger-only change. Relative to R042 all 87 originally complete readings are still exact. Six of the nine repaired readings keep the entire R042 tempo and lower assignments.

## Support still varies

The 80 ms diagnostic requires one crossing note to sound simultaneously with each full three-pitch upper grip and literal bass. It measures the longest continuous interval on each side. The formal coverage test can pass even when these intervals vanish.

- Case 72 slot 18 gains 0→120.442 ms on its shorter side. Slot 8 drops from 2.952 to 0 ms. The crossing 69 starts at tick 8160 after 67 ends at 8113.
- Case 92 slot 28 loses 368.714→0 ms. An earlier separate 64 plays in the full approach, then the crossing 64 starts at 27703 after 69 ends at 27329. The arrival has 866.783 ms of full support.
- The unchanged aggregate count hides this exchange. No claims about audibility follow from the mechanical threshold alone.

## Reproduction

Run from repository root with the R044 zip and extracted directory, plus the sealed R042 and R043 captures in `local/round043/transfer`. The driver checks the historical scripts against their hashes and uses two single-thread workers. The verifier independently compares the authenticated results and writes only under R044. The report includes the pitch windows and assignment differences. The old capture schema retains R043 rehearsal fields and omits the new internal R044 trace. All conclusions use the emitted schedule.

```sh
t=pretrain/round044/transfer
p=local/round044/player-c54b40fc27ad
.venv/bin/python -IB "$t/replay.py" "$p" 15caaca97244f158b611135b8696e0b0d29934012b5eef3ea75dd7070da0b1b9
.venv/bin/python -IB "$t/verify.py" "$p"
```
