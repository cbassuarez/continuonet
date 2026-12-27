# Activity after an extended seventh

The 17 changed ordinary readings lost **149 right-hand attacks**, from 1,664 to 1,515. Attacks beyond basic support fell by 148, from 1,185 to 1,037. Sixteen readings lost such activity. One gained three. Across 338 slots, 48 lost a combined 225 non-basic attacks and 29 gained 77. The number of slots with any such attack fell from 250 to 224.

The clearest change is on arrival. From the first repair onward, **all 35 reserved destinations play exactly two basic attacks over the held root**. All 100 non-basic attacks originally at these destinations disappear, including 24 on later joins where both policy and contact checks already passed. This accounts for 100 of the net 148 lost across entire performances.

| Arrival group | Joins | Right attacks R038 → R039 | Beyond basic support | Active slots | Tied root still held at one fifth |
|---|---:|---:|---:|---:|---:|
| Earlier, already correct | 12 | 47 → 47 | 30 → 30 | 7 → 7 | 12 → 12 |
| First correction | 17 | 104 → 34 | 64 → 0 | 11 → 0 | 0 → 17 |
| Later, originally faulty | 5 | 21 → 10 | 12 → 0 | 2 → 0 | 4 → 5 |
| Later, already correct | 13 | 46 → 26 | 24 → 0 | 4 → 0 | 11 → 13 |

## Where the activity went

The first approach loses another 23 non-basic attacks (57 → 34). The very next slot after the first arrival loses another 23 (73 → 50). These three adjacent slots lose a combined 110 non-basic attacks, including 64 at the arrival. Explicit new omissions applied to just three approaches. Later originally faulty approaches change from 21 to 19, later originally clean approaches from 45 to 51. Earlier attacks match. The [results](results.json) give the complete disjoint slot partition, with an additional overlapping view of immediate successors.

The eight changed exposed readings account for 61 of the net loss, two from the R028 panel and six from R038. No R035 request changed. Nine changed transfer readings account for 87. Each reading is a separate request and some use the same written ground.

## Which joins needed correction?

The original pre-reservation policy and the independent contact checks agree on exactly which joins failed. All 17 first failures lost the held seventh, nine also failed both moving lines, and one missed the early third. Ten renewed the original key by the first fifth and seven left it released at that probe. All 17 new roots start before the approach on the same physical key with no transfer. Finger counts are 10 thumbs, four index, two middle and one ring. Thirteen continue beyond the destination into the next slot. R028 case 34 continues one key across two earlier joins, so those earlier arrivals keep their exact activity while the eventual lift changes.

Of 18 later joins, **five** were faulty. All were before the written finish. Three failed both moving lines, one lost its tie and one missed the arrival third. Only one of the five needed a new literal tie. The other **13** had no original faults. At these 13 the root remains tied, with three starting before the approach and ten during it in each version. All nine nonterminal ones now continue the root into the next slot, up from five. Only four of 13 retain the identical root attack, release, pitch, finger and transfer record.

All four previously correct arrivals losing activity here are minor. These linked examples are insufficient evidence for a general difference between major and minor arrivals.

| Source and zero-based arrival | Role | Non-basic loss | Original root at one fifth |
|---|---|---:|---|
| R038 57, slot 15 | Before finish | 9 | Already lifted after a short literal tie |
| R038 61, slot 15 | Before finish | 9 | Already lifted after a short literal tie |
| R038 83, slot 15 | Return | 4 | Still held, complete grip |
| R039 87, slot 20 | Before finish | 2 | Still held, complete grip |

The last two rows isolate loss even where the full target chord was already sounding at the probe. They are useful controls for more selective reservation. Four previously clean terminal arrivals were already plain in both versions.

## Method and reproduction

This is a post-hoc description of changed outputs. No selective reservation or alternative performance was attempted. An attack counts as non-basic if its emitted action is other than place, spread or resolution. This includes melodic strands and is a proxy for activity. It does not identify a named ornament or prove a listening preference. Action ownership matches actual attack intervals in every measured slot. Each emitted note is checked against the fingering and action table. A tie requires the exact key to cross the join continuously. A long tie is still down one fifth of the way into the destination. Register, third and coverage results are checked against the pinned pair reports.

Run from the repository root. The first two commands replay the eight exposed changes in separate sealed interpreters. The last command also reads nine already verified transfer pairs, checks source pins, and writes the per-slot records under ignored local/round039/activity.

```sh
.venv/bin/python -IB pretrain/round039/activity/collect.py 38
.venv/bin/python -IB pretrain/round039/activity/collect.py 39
.venv/bin/python -IB pretrain/round039/activity/measure.py
```
