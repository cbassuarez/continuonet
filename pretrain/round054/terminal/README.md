# What happens after the last tonic bass?

**The most common extended gesture was a single ascending spread.** Upper keys still entered after 240 ms in 79 of 173 verified endings. In 58 of those 79, the player was completing a single triadic grip. Seven showed a narrow neighboring return or stepwise figure continuing past 240 ms. Only one such figure appeared in the two matched held works.

[Plan](PLAN.md) · [Aggregate measurements](results.json) · [Extractor](measure.py) · [Negative controls](test_measure.py)

## How the endings differ

All five scores close on their declared tonic after a root-position dominant. Verify the terminal score identifier, pitch and time against a unique performed bass strike. Two unanchored endings in work 004 are excluded. Pair 004 and 005 by the 33 musician and take-number combinations with both anchors available. These five works have appeared in prior studies.

| Endings | Takes | Compact | Single spread | Any upper after 240 ms | Spread ending after 240 ms | Later re-strike or pattern | Any upper after 500 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 001–003 | 105 | 50 | 37 | 38 | 27 | 8 | 21 |
| 004 matched | 33 | 9 | 16 | 23 | 15 | 1 | 10 |
| 005 matched | 33 | 15 | 15 | 17 | 15 | 2 | 14 |
| All available | 173 | 74 | 69 | 79 | 58 | 11 | 46 |
| Manually anchored subset | 35 | 15 | 13 | 14 | 10 | 3 | 9 |
| Plausible preceding interval | 162 | 72 | 65 | 72 | 54 | 10 | 41 |

* Read upper strikes from 60 ms before the bass through the final release. Require MIDI ≥48 and at least three semitones above the bass. The same classification counts result with 120 ms anticipation. A single spread has at least two distinct upper keys of the final triad, each struck once and held together at least 32 ms, with width at least 48 ms. A compact group meets the same test with a shorter width. Of 69 spreads, 68 rise with gaps of at least 8 ms. None descend throughout by that rule.
* The remaining 30 endings comprise four without new upper attacks, nine matching a pattern, four with repetition alone, five other simultaneously held groups and eight residuals. Eleven endings repeat a pitch, including seven of the nine with patterns. Seven have a neighboring return and eight have a stepwise figure, with overlap. See the [locked predicates](PLAN.md). These are movement proxies. The data do not establish which finger, which contrapuntal voice or which historical ornament was intended.
* No upper strike occurred after the final bass release, and none repeated the anchor key. Eight endings had an additional lower-region contact. Of 173 endings, 94 had no upper attack beyond 240 ms. In 161 the bass plus all three pitch classes of the written tonic still overlap for at least 32 ms from the last key-down. This test allows sustained notes from the previous harmony. It does not rule out additional dissonance.
* Two to five takes per person sharing a descriptor are repetitions by that person. These are descriptive take counts, with seven musicians and only five written endings. The matched panels are subsets. The test supplies no automatic rate for a different piece or instrument.

## Placement in milliseconds

Values are first quartile, median and third quartile. The bass strike is time zero. Each column has its own distribution.

| Measurement | First quartile | Median | Third quartile |
|---|---:|---:|---:|
| Last key-down | 7 | 203 | 520 |
| Bass release | 1,317 | 1,860 | 2,764 |
| Final key release | 1,353 | 1,880 | 2,764 |
| Hold after final key-down | 1,212 | 1,565 | 2,316 |
| Full tonic overlap from last attack | 1,102 | 1,492 | 2,060 |
| Last upper attack when still moving after 240 ms | 328 | 537 | 744 |
| Last upper attack for late repeats or patterns | 582 | 1,008 | 1,080 |

The 48 post-bass rising spreads of three keys within an octave began at median 129 ms, spanned 269 ms and completed at 424 ms. The first gap took 45.6% of the width. The last upper key entered at 16.6% of the realized bass duration. Restricting these cases to **no upper carry at bass entry** leaves just 12 from four musicians, with median start 73 ms, width 189 ms and completion 260 ms. Matched work 005 contributes none to this stricter subset. Actual bass duration and final release are outcomes, unavailable when choosing a gesture.

## Local reuse

Run `.venv/bin/python -IB pretrain/round054/terminal/measure.py` and `.venv/bin/python -B pretrain/round054/terminal/test_measure.py`. The first script writes aggregates. The six constructed checks cover sustained negatives, delayed spread, simultaneous attacks, re-strike, neighbor motion and bass-only behavior.

`measure.extract()` returns primary descriptors, the wider anticipation sensitivity and anchor diagnostics in memory. Use only the first list for a fit. Group by `w`, `m` and `take`. `anchor` is bass duration, `last` the last strike, `end` final release, `hold` their difference and `full` the final overlap. Durations and offsets are milliseconds. `anchor_seconds` is the absolute bass onset in the clip. `prior_quarter_ms` is the median of the last one to six contiguous verified intervals divided by each interval's score length. `planned_ms` multiplies this by `written_quarters`. `normalized_span` and `normalized_width` divide last strike and spread width by the plan. The 11 endings without an immediately preceding accepted interval lack this time base. No interpolation is used. The alternate anticipation records are for counting only.

Derived measurements from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). The [source credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../../player/ACoRD-LICENSE.txt) apply. No individual notes, music or source MIDI are written.
