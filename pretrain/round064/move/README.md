# Keeping a sweep while changing direction

[Playing instruction](PLAN.md) · [Decision rule](guide64.py) · [Physical checks](audit64.py) · [Controls](remember.json) · [Release changes](guard.json)

Each chord first has a playable sweep, with the bass and simultaneous partners already chosen. Keep the first visit to each key, the approach to a join, the neighbors of a grouped stroke, and some complete sweeps. At a free stroke consider only keys that can still reach the next committed note. Weight the directions using the [relative motion fit](../line/README.md), divided among alternatives in that direction. The preference for adjacent chord members and a return to the arc, the resistance to a third straight repetition and the choice of fixed strokes are playing instructions. They are separate from the learned probabilities.

The hand carries 17 played pitches across the next change. The network reads a maximum of eight preceding contiguous movements, breaking on repetitions and leaps over nine semitones. The time calculation and partner predictor still use the earlier elapsed clock and actual grouped attacks. Recheck the contact plan, moving parts, reach, constraints on the other hand, required pitches, seventh support and directed resolutions. Try up to three routes per grip. When an exit would lose an obligation, keep the planned route closer to the exit. Two complete rolls required this, both identical to the parent. A [negative test](guard.py) also rejects invented tails and changes to the recorded guide, selected route or trial count.

| Matched panel | Calls | Rolls retained | Changed MIDI | Exact 16-stroke loops before → after | On the last grip |
|---|---:|---:|---:|---:|---:|
| [Ordinary](ordinary.json) | 384 | 48 | 48 | 60.2 → 18.0% | 100 → 21.0% |
| [Additional](fresh.json) | 384 | 44 | 35 | 68.7 → 17.4% | 100 → 24.3% |
| [Directed](long.json) | 240 | 118 | 51 | 62.6 → 14.1% | 100 → 23.0% |
| [New](new.json) | 384 | 12 | 0 | no wave | no wave |
| [First draw](draw1.json) | 240 | 77 | 75 | 63.1 → 19.0% | 100 → 25.3% |
| [Second draw](draw2.json) | 240 | 74 | 72 | 58.9 → 16.7% | 100 → 18.4% |
| [Third draw](draw3.json) | 240 | 76 | 75 | 64.1 → 20.3% | 100 → 29.6% |

The [three draws](DRAW.md) use disjoint seeds conditioned on the initial ordinary gesture draw. They describe what happens *given* a request for a wave. These panels reuse 24 scores. The first draw prompted corrections and the last was checked after the last revision. Repetitions are measured only in matched wave cells, in overlapping windows with period two to eight. In the first panel shorter 12-stroke loops fell from 48.7% to 23.6%, whole periodic cells from 83 to 10 and median longest repetition from 24 notes to 14. The median span stayed an octave. Runs of three movements in the same direction fell from 19.2 to 16.0 per 100 strokes, a cost to the long sweep. No rule counts windows during playing.

In the first panel 602 of 4,108 lead pitches departed from the guide. Among 1,131 free decisions, 1,015 used eight movements. With the random draw, available pitches and earlier played notes held fixed, truncating the forecast to two movements changed 162 decisions, replacing it with uniform probabilities changed 230. Resetting the history at a chord change, including the repetition rule, altered 15 whole routes. The separate [played controls](remember.py) let differences propagate through the actual reader.

All 449 gestures survived. The 34,696 attack groups were checked against contacts and earlier laws. No bass attack, required target, registration, supported seventh or directed motion was lost. The seven inherited right-hand warnings were [confirmed in MIDI](handoff064.json) as a descent handed to the left thumb above the bass. Fourteen tempo maps changed, with ten changes of the wave's tick pattern, nine changes of bass release and one five-tick shift in an additional left-hand attack. In one roll two old partner strokes moved or disappeared and four partners were added. These differences are outside the matched listening windows.

## Development history

The [first attempt](initial/) lost bound pitches and shortened runs. The [second](second/) restored more of the planned sweep. [Suppressing octave echoes](third/) also interfered with other decisions. The [fourth](fourth/) passed the earlier panels but lost two destinations on the first draw. The [fifth](fifth/) moved contour choice after grip choice and preserved the moving parts. One gesture still declined. The present version keeps the entire planned grip when necessary. All checks use the ordinary reader. The [replay test](../verify.py) checks both archives, the panels, warning handoffs, precision study and example audio.
