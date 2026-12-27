# Does one key sound through both complete chords?

**At 80 ms per side, R028 passes 150 of 240 requested joins, up from 75. All statements pass in 45 of 96 takes, up from seven.** Both readers played 238 joins in 95 takes. The same request failed in each. This is a retrospective measurement on the frozen exercises. It changed no decisions or training targets.

## What counts

Use only joins with no recorded issue in the original [rank and tie test](run.py). Find the one continuous right-hand key crossing the bass change. In each written harmony intersect that contact with the written bass on its own MIDI track and both other right-hand keys at their actual octaves. Count the longest uninterrupted intersection on each side, using the emitted tempo map. The shorter of the two durations must reach the threshold. A re-strike of the common key cannot extend it. The complete grips need not touch the boundary. Additional sounding tones are allowed. MIDI release here means key up. Neither sample decay nor human perception is measured.

Each cell gives R027 → R028. The first four result columns count joins. The last counts entire takes, including failures in the denominator.

| Design | Requested joins | Original test passes | Any overlap | ≥80 ms | ≥150 ms | All ≥80 ms |
|---|---:|---:|---:|---:|---:|---:|
| D minor | 48 | 20 → 47 | 17 → 44 | 16 → 42 | 14 → 40 | 3 → 18 of 24 |
| F minor | 72 | 25 → 32 | 22 → 29 | 22 → 29 | 22 → 28 | 1 → 5 of 24 |
| B minor | 48 | 12 → 41 | 9 → 35 | 8 → 28 | 7 → 25 | 2 → 11 of 24 |
| A minor | 72 | 39 → 59 | 35 → 56 | 29 → 51 | 27 → 49 | 1 → 11 of 24 |
| **Test** | **240** | **96 → 179** | **83 → 164** | **75 → 150** | **70 → 142** | **7 → 45 of 96** |
| Separate C minor pilot | 48 | 16 → 41 | 14 → 39 | 14 → 39 | 14 → 39 | 0 → 10 of 16 |

No previously passing join fell below 80 or 150 ms at its respective threshold. At any positive duration, 82 joins gained and one lost overlap. In test index 9, D minor, minor arrival, harpsichord seed 28005, the second approach dropped from 78.04 ms to zero under the crossing A. The aggregate improvement hides this loss.

## Auditions

The six selected R028 pilot takes pass the earlier rank and tie test at all 18 joins. The stronger check passes at 16 joins, compared with three in R027. These are selected pilot examples. Each number below is the shorter of the two simultaneous durations in milliseconds, rounded after scoring.

| Pilot index | Instrument | Seed | Third over G | Pass 1 | Pass 2 | Before finish |
|---|---|---:|---|---:|---:|---:|
| 0 | Harpsichord | 71102 | Major | 638 | 0 | 325 |
| 1 | Harpsichord | 71102 | Minor | 570 | 0 | 351 |
| 2 | Harpsichord | 71103 | Major | 1,135 | 479 | 1,214 |
| 3 | Harpsichord | 71103 | Minor | 861 | 574 | 1,218 |
| 8 | Organ | 71102 | Major | 1,356 | 598 | 339 |
| 9 | Organ | 71102 | Minor | 1,402 | 597 | 350 |

For indices 0 and 1 the middle join carries the common G, but the crossing note never coincides with the entire approach grip and bass. The same limitation occurs in the original takes. Use indices 2, 3, 8 and 9 when demonstrating both complete grips across all three statements.

## What moved

Of 238 played test approaches, **200 → 176** have more than three distinct right-hand MIDI contacts overlapping the approach. Each contact is one unique attack, release and key, so a carried key counts once. Requiring more than three new right-hand contacts gives 177 → 156. Requiring more than three distinct onset times gives 176 → 155. These counts include all played approaches, irrespective of the rank test.

| New approach pitches in 238 played joins | R027 | R028 |
|---|---:|---:|
| At least one pitch class outside the written upper grip | 165 | 145 |
| Outside the exact grip only by octave | 35 | 31 |
| Only the grip keys, no repetitions | 38 | 62 |

In the 55 takes with selected repairs, more than three contacts occurred in 107 → 83 of 129 approaches. A strike at least 150 ms into the approach occurred in 107 → 85, including two simple placements per arm. Late strikes outside the exact grip occurred in 102 → 82. None of these counts establishes the presence or quality of an ornament.

All six R028 auditions start with three plain upper contacts on the first approach. On passes two and three, indices 0, 1, 8 and 9 have eight contacts including additional pitch classes. Indices 2 and 3 have five then four contacts, with the extra pitches in other octaves of the grip.

## Reproduce

Run `.venv/bin/python -IB pretrain/round028/overlap.py` from the checkout with both frozen players and [the 112 requests](frozen.json). The [audit](overlap.py) uses one interpreter per checkpoint in sequence. It matched all 221 emitted MIDI digests and three decline records across 224 attempts. [Per-join results](overlap.json) include arm, case index, event, activity, original issues, exact crossing key and durations for eligible joins. A missing duration means the earlier rank or tie check failed. Zero means the required contacts never coincided for positive time.
