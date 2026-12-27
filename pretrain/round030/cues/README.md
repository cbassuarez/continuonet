# One changed gesture in a retained four-chord statement

**Seventeen of 96 source performances admitted a legal change to the earlier activity bit.** They cover ten distinct seed numbers, four original bass lines and both instruments. Every qualifying pair changed the emitted MIDI while keeping the clock, bass and all other contacts and fingers fixed. Four sources also admitted two different active strokes with identical measured histories. This screen tests the earlier gesture only. It has no later decision or listener outcome.

[Protocol](PLAN.md) · [Frozen panel](frozen.json) · [Source checks](run.py) · [Results](results.json) · [Changing pairs](pairs.json) · [Matched control pairs](controls.json)

## Exposure and selection

Every original line has four single-figure bass events, then two preview attacks copied from the beginning. Every source passed the uncontinued reading and the R029 judgment at the four-event cut. The instrument pair shares each of six preassigned draws per line. Event 1 is the second bass attack.

| Design | Eligible harpsichord sources | Eligible organ sources | Accepted strokes |
|---|---:|---:|---:|
| arc | 2 | 1 | 4 |
| fall | 2 | 2 | 4 |
| neighbor | 3 | 4 | 7 |
| rise | 2 | 1 | 6 |
| answer, turn, separate, thirds | 0 | 0 | 0 |
| **Total** | **9/48** | **8/48** | **21/480** |

For each source, try the five existing right-hand strokes in native order. The first qualifying pair for each line and instrument is at indices 0, 1, 20, 21, 36, 37, 66 and 67 in the source panel. Field `first` in [pairs.json](pairs.json) identifies the earliest mode for that specific draw. Multiple modes or keyboards at a shared seed are dependent observations. The same full panel was replayed to count every stroke refusal, including sources with a crossing key or no fresh strike. The 21 accepted records reproduced exactly. No new draws were added.

The native guard refused 196 requests for grip or carry count, 185 for a committed line, 34 for an outgoing tie, 20 for no required diatonic path, 14 for too short an event, eight for a prepared contact and two for a short grip or early release. All refusals preserved the original MIDI. Thirty-nine source performances had at least one fresh right-hand strike crossing the following bass attack. The first reported reason can precede that check.

## Strength of the cue

All 21 accepted comparisons changed the R025 activity label from zero to one. Thirteen passing gestures added two attacks to three, one crush added one and one alternating stroke added six. The six held sweeps kept two fresh attacks around a sustained third key. Their timing alone changed the bit. The activity test counts a fresh upper strike at MIDI 48 or higher and at least four semitones above the bass, from the later of 145 ms and 20% of the event up to but excluding 80%. A response to this bit would not establish memory for which gesture was played.

No comparison of the original reading to a stroke kept the bit fixed. [The secondary controls](controls.py) therefore compare every pair of different accepted strokes from the same source with the same activity. These keep all five observed features equal at all four events. Each control has two different MIDI digests and two different physical history digests immediately after the cut.

| Source index | Instrument and seed | Both activity flags | Stroke choices |
|---|---|---|---|
| 2 | Harpsichord 30102 | 1, 1 | crush and passing |
| 66 | Harpsichord 30134 | 1, 1 | held up and held down |
| 67 | Organ 30134 | 1, 1 | held up and held down |
| 70 | Harpsichord 30136 | 1, 1 | held up and held down |

## Checks and reuse

The two arms share the same uncontinued call to `reader.chains(**cfg)`. A stroke uses `strokes24.apply(p, mode, event=k)` on that original. Recheck both full MIDI streams and assignments, including the preview. Independently call `join29.judge` with `keep=4` and no prior state on each arm. Keep only the actually committed attacks and their clipped releases for the four observations. Index 66 needed one assignment edit at the cut in each arm. The comparison binds the post-cut assignment rows as well as each full original assignment. Every earlier or later key and transfer, the complete left hand, registration, actual upper octave assignment outside the cue, physical clock, ending grip, obligations and pause must match.

Each pair stores the source configuration, zero-based index and event, stroke mode, full MIDI hashes, after-state hashes, committed contact counts, and one four-by-five feature array per arm. The columns are activity centered at 0.5, log₂ written quarters, downbeat, pulse, and log₂ seconds per quarter. The outside digest covers the invariants compared directly by [run.py](run.py). The final preview is excluded from observation. To reuse a source after an earlier job, repeat both judgments with exactly the same incoming state. A successful source gives no guarantee of a legal bridge from another hand. Require equality of the later hand history before attributing a later difference to the measured cue.

Run from the repository root with the local sealed archive already unpacked. The detailed refusal log stays under `local/round030/cues`. No model, browser or application state is changed.

```sh
.venv/bin/python -IB pretrain/round030/cues/run.py
.venv/bin/python -IB pretrain/round030/cues/controls.py
```
