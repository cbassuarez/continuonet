# A turn after the arrival on twelve unseen bass shapes

**87 of 192 interior arrivals allow a single turn with the adjacent finger.** There is at least one such position on every design and in 64 of 96 requests. The signed-byte score saves one additional validation over a simple free-finger rule. On ten occasions it moves the turn from the fifth to the third. The test measures mechanical possibilities. It cannot tell us which voice a musician would choose or how often a half cadence merits an ornament.

[Plan](PLAN.md) · [Frozen panel](panel.json) · [Shape screen](frozen.json) · [R036 and R037 observations](results.json) · [Held predictions](ranking.json) · [Choice comparison](choices.json)

## What is new

The four C minor, four E minor and four G minor exercises use 2/4, 3/4, 4/4 and 6/8 at quarter speeds 64–101. We crossed each with two fresh seeds, organ or harpsichord and both written thirds. The twelve complete pitch-class interval sequences differ from 58 shapes screened in 18 prior JSON files. A draft matched a prior transposition and was replaced before freezing. Rhythm, register and figuration cannot create an extra shape. The short falling semitone is deliberately shared. Earlier studies also used these keys. Closely related settings and repeated statements do not count as further independent sources.

For the named C minor case, A♭2 with 7, 6 and 3 falls to G2 with 8, 5 and B♮ or B♭. Across three designs with those exact bass notes, a turn is feasible at **11 of 24** interior major arrivals and **17 of 24** minor arrivals. The first paired examples using the same route on both thirds are on the 3/4 line at seed 38183, slot 15 from zero. Harpsichord indices 10 and 11 and organ indices 14 and 15 all take the fifth upward. The fourth C minor design places the bass one octave higher.

## What reached the solver

The unaltered R036 player accepted all 96 requests. Of 240 written joins, 224 passed both ranked downward motions, exact common key held across the bass onset, key coverage, bass and early third. Eighty-three requests passed every join. The remaining 13 requests account for 26 excluded interior sites. Keeping them in the denominator protects the original decision against partial successes elsewhere in the piece.

| Interior subset | Written | Passed initial filters | Any legal finger | Adjacent in pitch direction |
|---|---:|---:|---:|---:|
| Reserved | 107 | 80 | 70 | 69 |
| Unreserved | 85 | 22 | 18 | 18 |
| Major | 96 | 49 | 39 | 38 |
| Minor | 96 | 53 | 49 | 49 |
| Harpsichord | 96 | 51 | 44 | 43 |
| Organ | 96 | 51 | 44 | 44 |
| All | 192 | 102 | 88 | 87 |

A natural hold must be present at the exact written pitch in both grips and in the actual contacts. The unreserved denominator also includes arrivals that failed to hold. In addition to the incomplete readings, 52 sites had a committed line and 12 lacked the required configuration of one sustained and two fresh upper keys. The initial filters passed 102 sites. Of 408 attempted directions, 49 lacked a diatonic step, 46 conflicted with an alteration or occupied pitch, and 19 ran out of time. Three sites had no remaining proposal. Of 294 proposals, 141 lacked a fixed fingering and six had a host transfer. Among 147 legal routes, 121 used the adjacent finger in pitch direction. Four deliberate corruptions per legal route caused 588 expected refusals. No existing notes in other parts, clock intervals, principal finger or unrelated transfers could change.

## External ordering

We held the outcomes back until the [training method](../learning/PLAN.md) and models were fixed. The 99 sites with proposals include 12 where every direction fails, costing 23 validations under each order. The 93 other interior sites cost zero route validations. Every order retains all proposals and the same oracle ceiling of 87 playable sites. Losses average among proposals within each shape, then equally across shapes. Counts of validations measure search work and do not imply a wall-clock speedup.

| Order | First legal / 99 | Calls | Calls per proposed site | Calls per interior site | Log loss | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Fixed, pooled probability | 36 | 179 | 1.808 | .932 | .67453 | .24074 |
| Free adjacent finger | 86 | 111 | 1.121 | .578 | .03898 | .00729 |
| Shuffled | 52 | 165 | 1.667 | .859 | .66139 | .23425 |
| Floating point | 87 | 110 | 1.111 | .573 | .03692 | .00720 |
| Signed byte | 87 | 110 | 1.111 | .573 | .03676 | .00720 |

The one extra first hit over free-finger ordering came at index 52, an E minor 6/8 organ return, slot 7. Quantization moved a probability by at most .002899 and changed no first proposal or eventual route. Compared with fixed and free-finger ordering, the byte order changes 13 delivered choices. Ten move from the fifth to the third and three reverse direction on the fifth. The model changes which notes sound, although the training labels contain no musical preference.

## Native delivery

The [first native comparison](player-75ce5f2e37cf.json) matched every requested MIDI and finger witness but did not check the tuning table. The [corrected build](player-16c2763d2d43.json) repeats all 336 calls with an independent per-key tuning check, contact-derived movement and attack counts. All 96 ordinary readings match R036 exactly in MIDI and fingering. The byte order took the predicted 110 validations. At 87 selected sites the issued MIDI and full finger assignments match the isolated witness. The other 153 requests kept the unmodified performance. All 48 terminal controls stayed fixed, as did every slot in the 13 initially incomplete readings. Their faulty slot indices are in the corrected report.

The turn reaches 65 of 144 returns and 22 of 48 pre-endings. It occurs in 38 major and 49 minor cases, 43 on harpsichord and 44 on organ. The moving voice is lowest in five cases, middle in 45 and highest in 37. The fifth moves up 51 times and down eight. The third moves up 15 times and down 13. No other key, lift, finger change or tempo event had to move.

The complete tuning table matches the set of sounded MIDI keys on all 336 calls. Every neighbor on this panel already occurs elsewhere in the original reading. A separate exercise is needed to demonstrate that an entirely new key gets a new tuning entry.

## Reproduce

Run from the repository root with the original R036 and corrected R038 player directories beside their archives and the [frozen scoring files](../learning/README.md). The scripts check pinned inputs. Raw observations and route-level predictions remain under `local/round038/transfer`. The final step uses three workers, the first study two. The first-seal comparison is historical evidence and is unnecessary to verify the corrected player.

```sh
D=pretrain/round038/transfer
.venv/bin/python -IB "$D/freeze.py"
.venv/bin/python -IB "$D/study.py"
.venv/bin/python -IB "$D/summarize.py"
.venv/bin/python -IB "$D/validate.py"
.venv/bin/python -IB "$D/choices.py"
.venv/bin/python -IB "$D/delivery.py" local/round038/player-16c2763d2d43
```

Each request starts again from its own unmodified performance. The results cover native playback schedules for explicit positions. They do not establish the result of simultaneous insertions, streaming or listening judgments.

