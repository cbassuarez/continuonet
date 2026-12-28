# Choosing a bass viol fingering

**Catalogue version.** The register audit and matched schedules below use the earlier catalogue, before the [Bourrée, Gavotta, Passepied, Rondeau and Siciliana revisions](../../dev/practice/SOURCES.md#where-to-listen). Its 16 forms contained 1,155 bass events. Rerunning the preview and form tests reads the current scores. The training and held comparisons use enumerated grips independently of the catalogue.

## Decision before fitting

I want the player to keep a practical stopping hand across a bass change when an inner note can stay, while preserving access to every one of the existing bass pitches. It can know the previous grip, the incoming chord proposal, the instrument and elapsed seconds. Train on enumerated transitions between playable grips including single notes, common contacts, changing upper parts on one bass, full changes and no movement. Compare the frozen first head, a low-fret rule, an ablation without history and shuffled choices on bass classes D, G and B flat. Keep those classes out of both bass positions during training. If any feature is constant across training choices, or the fitted ranking loses on mean held cost against the first head or history ablation, hold the fit. Show me the first changed hand at a matched seed on the Corrente and ask whether the next attack still sounds connected. A later listening test needs a real instrument bank.

The other candidates for study are octave placement and speed-dependent damping. Written contours can reveal a misplaced octave even if it makes the chord cheaper. A register change alone can affect the perceived weight of the bow. Measured lifts could teach separation, but sample tails and room sound can imitate it. Hold these apart from the learned choice. Use a deterministic register plan and a geometry-based lower bound on transfer time here. Keep all harmonic, meter and ornament weights fixed.

Fit a pairwise logistic head with 24 Newton steps, L2 coefficient 0.4 and equal total comparison mass per decision. Use a seeded random-winner control (42017). Reuse the existing split as a mechanical validation set. The first checkpoint is preserved in ignored `local/instrument_practice/hands-original.json`, SHA-256 `2f667700aa3e40e4bfae927c84ba114904ffba1ee1e925170199dcb3a7eb2929`. Its weight vectors and original feature definitions are in the trainer so reruns have the same comparator. This independent study has no player votes. The two pending keyboard reviews remain blind.

## Instrument geometry

[Hands](hands.py) keeps the six-string bass viol in D. Number strings from the high D at 1 to the low D at 6. [Gambe.de’s bass viol](https://www.gambe.de/bass-viols.html) gives a 68 cm example. The [Viola da Gamba Society of America](https://www.vdgsa.org/_files/ugd/d4b545_fba5a064eaad4df0b0ec9005c26cd76c.pdf) describes seven tied frets and the characteristic register they serve. The solver limits the viol to seven frets, with 0 indicating an open string.

Average the six intervals in cents from each open pitch to its keyboard target for a given fret. With mean interval d and scale length L, place the tie at L × (1 − 2^(−d/1200)) from the nut. All six strings share this tie. A separate keyboard match on each course could put the same fret in two places at once. [Luteshop’s account of fret placement](https://luteshop.co.uk/articles/tuning-temperament/) discusses adjustments to unequal temperaments. Our average is an engineering choice. It does not identify a historical temperament for a particular instrument.

| Scale | Fret 1 | Fret 4 | Gap | Modeled reach |
| --- | --- | --- | --- | --- |
| Viol 680 mm | 39.43 mm | 136.00 mm | 96.57 mm | Inside |

The following limits are **teaching proxies**. Assign one finger per stop within a four-fret frame, no barré. Bound axial separation at 52, 91 and 118 mm for fingers one, two and three indices apart. The same course cannot be stopped twice. A viol can sound two adjacent strings. No source here measures individual limits.

Estimate stopped-hand transfer time from the larger of frame displacement and any reused finger’s travel, including a nominal 10 mm per course of lateral motion. Allow 1.65 m/s and 8 ms for seating on movement. Entirely open contacts leave the hand free in this local check. The viol’s bow scheduler tracks its own retained position. The estimate omits wrist rotation, individual hand size and measured pressure.

## Register ahead of fingering

Choose a mapping from written MIDI pitch to playable pitch once for the supplied line. Return the identity if possible. Otherwise start from the original nearest-octave mapping and whole-line shifts suggested by the missing pitches. Try both pitch orders and make strict improvements to a cost for displaced events, changed intervals, reversed contours and exaggerated leaps. Count successive written pitches together, giving the most protection to steps. This bounded search has no claim to global optimality. Repeated written pitches in the supplied line receive identical octaves. The planner sees the score and has no access to future performed grips.

A separate audit parsed the 38 local presets through the score reader, counting 1,486 slots. Compare the old per-note octave choice to the new register plan. Count a written step of one or two semitones that turns into a leap of at least ten. The viol had zero such leaps under either method. Its low C2 in the Bach Passacaglia remains displaced to C3 because the lowest string here is D2.

## Evidence in the fit

The teacher proposes a single bass, a third, a triad, a sixth chord or a seventh. The viol can play the bass alone or add one reachable upper tone. The previous hand can be a single bass or a compact playable chord chosen independently of the target. A bass can repeat or move by a step, fourth or fifth. Elapsed times are 0.24, 0.8 and 2 seconds. A held bass class excludes the entire choice set from fitting. No previous bass belongs to a held class in training. Other chord members can still use these notes.

The label balances high stops, extension, crossings, elapsed time, chord coverage and exact contacts retained at the same finger. The outer feature marks a grip on either edge string. Skips count strings crossed beyond an adjacent move by the bass. The former method used single bass priors and a fixed outer-bass flag. The old outer, retention and skip features never differed within a training comparison. The new fit fails if any comparison column is invariant.

| Instrument | Train | Chord changes allowing common contacts | Pair comparisons | Held | Exact best on held |
| --- | --- | --- | --- | --- | --- |
| Viol | 3,396 | 483 | 7,874 | 1,599 | 97.31% |

Mean excess editorial cost above the best available grip follows. All controls rank the same legal options. The static control removes incoming contacts at inference. The shuffled control randomly permutes labels within each training choice set.

| Instrument | Fitted | First head | Low fret | Static | Shuffled |
| --- | --- | --- | --- | --- | --- |
| Viol | 0.0027 | 0.0301 | 0.0476 | 0.0103 | 2.5562 |

Every excluded bass class improved against the first head. On viol D the static and low-fret controls each beat the fitted cost 0.0005 to 0.0007. The per-class results and nonzero comparison counts are in [hands.json](hands.json). The evaluation measures reproduction of a synthetic teaching rule. It contains no recorded fingerings, independent player observations or judgments of tone. Overlapping chord counts are decisions with at least one shared contact available, including open strings. Repeated timings and grips are correlated.

## Matched native schedules

Freeze one keyboard proposal for each of the 16 complete forms at seed 71102. Disable the separate course response in this test process to isolate the hand fit. Run the native string projection twice with the same bass clock, register plan, feasible grips, timing and ornament rules. Substitute only the first head and its own feature computation for the comparison. Each side feeds back its own chosen contacts. The following are zero-based event numbers and the first ten hex digits of each schedule hash.

| Piece | Instrument | Changed grips | First change | First schedule | Fitted schedule |
| --- | --- | --- | --- | --- | --- |
| Corrente | Viol | 0 of 72 | None | `501002140a` | `501002140a` |
| Allemanda | Viol | 1 of 92 | 89 | `85e25fb7d7` | `ba4b218efd` |
| Gavotta | Viol | 1 of 42 | 37 | `89913adc14` | `e55b3e34e6` |

The viol changed only 2 of 1,192 grips. Both add E3 on course 4 at fret 4 over A2 on course 5 at fret 2. The other 14 schedules were identical. Despite the held cost improvement, the fit has little effect on which string carries each bass. The [position audit](POSITIONS.md) found that both rankings always chose the lower total fret number in 959 cases with a second placement for the same MIDI pitches. Keep this as a local study. The schedules establish changed performance instructions only. Listening quality and player comfort remain open.

## Reproduce locally

Run from the checkout root. The trainer rewrites the independent study checkpoint. The tests read it from disk. The preview checks need the local R106 player and sibling site checkout.

```sh
.venv/bin/python -IB pretrain/instrument_practice/fit_hands.py
.venv/bin/python -IB pretrain/instrument_practice/hands_test.py
.venv/bin/python -IB pretrain/instrument_practice/hands_test.py --preview
.venv/bin/python -IB pretrain/instrument_practice/hands_test.py --forms
```

The basic check tests fret positions, reach, preserved single-note access, common-contact transfers, short register cases and held decisions from disk. It encountered 161 distinct viol grips. The preview adds the register audit plus Corrente and Allemanda. The final command covers all 16 forms instead of the two excerpts.

## Revised dances

With the revised pickups and couplets, a separate draw for diminutions, and the return policy disabled for this comparison, the 16 forms contain 1,225 grips. At seed 71102 the refit and the earlier hand now differ at just one. At Allemanda event 89, course 5 fret 2 gains an upper E on course 4 fret 4. Corrente and Gavotta are unchanged controls. The [gesture responses](RETURN.md) are separate from this learned choice. An audit of the 38 pieces now finds 1,519 proposal slots and no step turned into an octave jump by either register plan.
