# Would another string save a trip?

## Decision before fitting

I want the viol to consider the course on either side of one proposed note. Keep the three MIDI pitches, both outside positions and nominal timing fixed. I can see a planned next grip. I cannot see its performed attack, future bow position or a player's preference. Teach from enumerated single-note triples and a separate run of the stroke scheduler. Include repeated notes, a level crossing cost, established higher stops and turns on either side. The short C–E interval is the only neighboring pair with two placements in the first four frets. A first-position-only teacher would lose its positive examples when E was held out.

Hold out each whole center pitch class in turn. Neighbors may use it. Use a 24-step ridge logistic fit with penalty 0.4, seed 42017 for shuffled labels and a 0.5 cutoff. Compare with the earlier fit, lowest stop, staying on the two outside notes’ string, and a fit blind to the second move. Count missed useful switches and unwanted switches separately. Hold if either neighbor adds no evidence against the simpler rules, an equal-distance control changes, a switch alters pitch or adds a shift, or the checks on the existing 19 turns find extra onset delay. Report unguarded decisions separately. Keep every result offline.

The first changed turn in catalogue order is the future listening candidate. Can a player hear an easier connection, or only a different recorded attack? The sample and dynamic can explain a change on their own. Future questions are preparing a higher hand before the turn, which may simply move the shift earlier, and changing the bowing, where more continuity could come from slurring alone. Keep those choices fixed. The two existing keyboard reviews remain pending.

## What was taught

The [trainer](fit_excursions.py) starts with all 16 pitches that have two placements. Each outside note can use any single stop or open string within seven semitones of the center. This gives 8,944 triples. They reuse the same geometry extensively. There are no player observations. Synthetic timing variants stay together as **one** choice. The 12 fits each withhold one entire center pitch class, across octaves, before fitting. The native examples motivated the question and remain diagnostic.

Start on the lower fret. Offer the higher one only when its frequency differs by less than 0.001 cent, the total number of strings crossed decreases and neither edge adds hand transfer time or neck displacement. The [same hand model](HANDS.md) retains its last frame through an open string and defaults to first position on an open start here. This is the geometry rule. To teach a switch, also require that neither attack comes later in any of four [stroke schedules](viol_gesture.py). Try separate and connected strokes with 180 and 540 ms per note, feeding the changed hand and bow into the following note. Only 125 triples qualify.

The fitted score sees the two placements’ differences in fret height, open status and tuning. Each side adds changes in crossings, transfer time, frame displacement and repeated contacts. The raw incoming and outgoing fits each drop the opposite side entirely. The geometry filter always uses both sides. The earlier [grip fit](hands.json) gets the preceding note and a fixed 540 ms. Its original held classes were D, G and B flat. The stay rule takes the high stop whenever both outside notes use that course.

## Held center pitches

| Rule | Switches | Missed | Unwanted | Errors |
| --- | ---: | ---: | ---: | ---: |
| Lower fret | 0 | 125 | 0 | 125 |
| Earlier fit | 25 | 125 | 25 | 150 |
| Stay on outside string | 1,024 | 72 | 971 | 1,043 |
| Geometry alone | 143 | 0 | 18 | 18 |
| Incoming fit | 52 | 117 | 44 | 161 |
| Outgoing fit | 26 | 121 | 22 | 143 |
| Shuffled labels | 0 | 125 | 0 | 125 |
| Both neighbors | 65 | 70 | 10 | 80 |
| Both with geometry filter | 60 | 70 | 5 | 75 |

On the 2,822 rows centered on the earlier fit's held classes, the two-neighbor fit made 16 errors, the earlier fit 36 and geometry alone eight. Geometry has an advantage built into the label. All 18 of its excess delays were between 0.238 and 0.676 ms at worst across the four schedules. A one-millisecond tolerance would accept all 18. The distinction has no demonstrated perceptual significance.

The unfiltered fit left all 8,944 identical-position substitutions alone. It switched once among 4,376 equal-crossing alternatives. The proposed G3 kept the following finger in place but merely moved the crossing one note earlier. The geometry filter blocked it. Those counts measure agreement with a particular movement objective.

## Why the fit stays offline

Holding out E removes the only two-position center with both choices inside first position. The fit missed all 49 positive cases among these 256 triples. Staying on one string caught 25. Geometry alone caught all 49.

On the revised catalogue, the seed 71102 [position audit](position_audit.py) found 19 turns with direct sample coverage where the higher fret removes an entire excursion. The fit switched on **none**. Neither did the previous grip fit. Staying on the outside string would switch on all 19, including eight with an extra delay in the existing two-attack replay. Geometry qualifies four. The Allemanda at events 18, 51 and 71 and Sarabanda at 51 could take E3 at fret 4 of the C string. All four retained tuning and avoided extra delay. The Sarabanda had a difference in mapped recording layers. The fit left all 145 paired single-note controls with equal crossing distance unchanged. No changed native turn remains for a listening comparison.

The result fails the planned checks. The additional neighbor helped the synthetic classifier, yet it failed where the first-position alternative matters. No inference about player comfort, sound or preferred fingering follows. The fit assumes a fixed planned next grip. A live player would also need to handle a changed plan.

## Reproduction

Run `.venv/bin/python -IB pretrain/instrument_practice/fit_excursions.py` from the checkout with the saved `local/instrument_practice/positions-revised.json` from `position_audit.py --details`. This reads the archived baseline without mounting a player. Only the ignored `local/instrument_practice/excursions.json` is written. It includes input digests, fold weights reloaded for evaluation, errors by class, example failures and each native turn. Two runs gave SHA-256 `bfd2757a6d2cf2f4337b5ac53255e9f35076867a11d2e6b9fa6bedac4a234b5c`. The input audit digest starts with `6737370e88ed`. The earlier fit starts with `0779ed3def7a`.
