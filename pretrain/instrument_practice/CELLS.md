# Which written subdivision fits here?

I want the player to distinguish a rare placement from a rare rhythm. Given a starting attack, a written span and the knowledge that the span is subdivided, compare alternative patterns over the same amount of score time. Preserve even choices, reversed inequalities, uneven triples, repeated equal notes and a residual class. Treat a missing pattern as uncertain. The strongest rival explanation is that a tune or a long movement dominates the counts.

## Fixed design

Use the existing MR05 upper score rows only. Hold out concerts 11–14 and Parnasse as in [fit_time.py](fit_time.py). Keep the excluded eighth prelude outside the study. Split before extraction. Select context depth by leave-one-collection-out prediction within the remaining groups only. Give every title equal weight inside each fitted context. Average loss first by title and then by collection at evaluation. Report all held collections and fallback coverage. Keep the study out of playback, including after any improvement.

Test fixed spans of 0.5, 1, 1.5, 2 and 3 written quarters, including off-pulse starts. Within one voice, segment and written measure, require at least two contiguous untied notes exactly filling a span. Keep longer subdivisions as “other”. Fit global frequencies, written span, meter, pulse phase, then title-derived idiom. Require 12 windows, three titles and two distinct collections for a local estimate. Smooth each supported estimate by three titles of its parent. Include a uniform rival. A missing or thin context inherits its parent. Choose the smallest mean validation log loss, breaking ties toward the simpler context.

## What changes with placement

In 4/4, a written dotted eighth and sixteenth fills one quarter. On a beat after the downbeat it appears 278 times in 950 eligible training windows. Halfway through a beat it appears **zero times in 557 windows** of the same width. The fitted probability falls from 28.2% to 1.5%. A blanket penalty on that duration pair would miss the difference.

The following are raw counts from the training split for a one-quarter span in 4/4. The columns show selected alternatives only. The denominator includes all eleven classes. Fractions indicate how far the first attack falls into a pulse.

| Start | Titles | Windows | 1:1 | 3:1 | 1:3 | 1:1:2 | 2:1:1 | 1:2:1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Downbeat | 25 | 261 | 116 | 27 | 0 | 0 | 71 | 0 |
| Later beat | 25 | 950 | 326 | 278 | 0 | 1 | 101 | 0 |
| +1/2 | 25 | 557 | 206 | 0 | 0 | 177 | 21 | 0 |
| +3/4 | 21 | 432 | 0 | 0 | 179 | 0 | 0 | 56 |

The short–long pair at +3/4 puts the second attack on the next beat. Its 179 appearances provide little evidence for starting that pair on the beat. The three-note alternative 1:1:2 likewise gains from a half-beat offset, rising from 0.7% on later beats to 22.3% at +1/2 after weighting and smoothing.

Changing the meter changes how much of a pulse that quarter fills. At a later pulse in 6/8 the same quarter occupies two thirds of a pulse and gives 28 instances of 3:1 among 241 windows. In 2/2 it occupies half a pulse, with zero in 44 windows from just five titles. For a **full** 6/8 pulse of 1.5 quarters, the downbeat has 167 equal triples, 55 long–short pairs (2:1) and zero short–long pairs (1:2) in 296 windows. At +2/3 there are 133 equal triples, zero long–short and 61 short–long in 267 windows. The rare direction reverses.

## Predictive check

The 19,821 prepared rows yield 19,549 overlapping training windows across 73 titles in 11 collections and 9,135 held windows across 26 titles in five collections. Each new level includes earlier levels. Lower mean negative log probability in nats is better.

| Information available | Training folds | Held collections |
| --- | ---: | ---: |
| Uniform | 2.39790 | 2.39790 |
| Global | 1.86061 | 1.78499 |
| Span | 1.28188 | 1.29503 |
| Meter | 1.16973 | 1.15277 |
| Phase | 1.03079 | 1.00776 |
| Idiom | **1.02143** | **1.00357** |

The training folds selected idiom. Phase had direct support in 8,969 held windows. Idiom had direct support in only 1,819 (19.9%), with the others falling back. Its training-fold coverage was 4,254 of 19,549.

| Held group | Titles | Windows | Idiom matches | Span | Meter | Phase | Idiom |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| c11 | 8 | 2,205 | 1,243 | 1.38633 | 1.19210 | 0.95290 | 0.91444 |
| c12 | 3 | 1,347 | 0 | 1.36372 | 1.10319 | 0.98974 | 0.98974 |
| c13 | 4 | 1,190 | 79 | 1.13126 | 0.98224 | 0.86543 | 0.86982 |
| c14 | 4 | 1,566 | 497 | 1.22103 | 1.03026 | 0.84960 | 0.86270 |
| Parnasse | 7 | 2,827 | 0 | 1.37283 | 1.45606 | 1.38116 | 1.38116 |

Adding phase improves on meter in all five groups. Span alone still wins on Parnasse. The small mean improvement from idiom comes entirely from c11, with losses in c13 and c14. Only title matches for allemande, prelude, air and sarabande have supported contexts. The results do not establish any exceptions for a siciliana or regional dance.

## Boundaries and reproduction

These Couperin upper parts describe written subdivisions. They supply no clock, played inequality, instrument assignment for a continuo player, or modern comparison group. A window can straddle a pulse inside a bar. The same attack can start several overlapping windows, so counts are dependent. The fit conditions on an exact subdivision already being present. It cannot tell us when to subdivide, how often to rest, or whether an absent pattern is historically impossible. The reserved works have served earlier studies and should be treated as a recurring diagnostic.

Run `.venv/bin/python -B pretrain/instrument_practice/fit_cells.py` from the repository root. [cells.json](cells.json) contains the input SHA-256 digest, selection, validation and held losses, and 223 aggregate contexts without score rows. Keys append span in quarters, written meter, onset phase and optional title stem. `down` means bar onset, `pulse` means a later pulse, and offsets use the prepared `beat_unit`. Each entry gives support in windows, titles and collections, raw counts and fitted probabilities in `labels` order. The root prior is uniform. Every fitted class retains positive mass. No player consumes this table.
