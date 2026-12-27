# R040 sensitivity to fractional ticks

**Nearest-tick conversion let five delivered gestures fall just short of a written minimum.** The stricter calculation retained all five, with exactly one tick of internal displacement each. The candidate set and order, played requests, failed attempts and register choices were unchanged. This is a diagnostic after disclosure. It leaves the original locked transfer verdict and archive intact.

[Plan](PLAN.md) · [All 84 proposals](offers.csv) · [Counts, comparisons and digests](results.json)

## What the stricter clock changed

| Panel and case | Keyboard | Slot and role | Arrival | Bound | Nearest, ms | Ceil, ms | Shift change |
|---|---|---|---|---|---:|---:|---:|
| R035 48 | Harpsichord | 11, fifth | Return | Final ≥100 | 99.987 | 100.716 | −1 tick |
| R038 40 | Harpsichord | 13, fifth | Before tonic | Final ≥100 | 99.780 | 100.889 | −1 tick |
| R038 64 | Harpsichord | 13, fifth | Before tonic | Final ≥100 | 99.862 | 100.723 | −1 tick |
| Transfer 7 | Organ | 15, third | Before tonic | Joint ≥150 | 149.886 | 150.866 | +1 tick |
| Transfer 18 | Harpsichord | 23, fifth | Before tonic | Final ≥100 | 99.729 | 100.546 | −1 tick |

Across these five readings, twelve internal onsets and twelve internal releases moved one tick each. The first principal onset and last release, all intervening note durations and gaps, pitches, ordering, all other right-hand contacts, left hand, assignments by strike including transfers, registration, score and tempo stayed fixed. The MIDI and the timestamped assignment fingerprints changed as expected. Both versions passed the native keyboard and substitution checks. No listening comparison was made.

The largest deficit on a played gesture was 0.271227083 ms, on transfer 18. Four further offers missed only the 100 ms bound. All four were declined for exactly the same reason on paired native calls. R028 57 changed an earlier action or the left hand, R028 80 lacked adjacent fingers, R035 51 changed the later count, and transfer 76 changed the score. Transfer 76 had the largest deficit overall, 0.2939375 ms.

## Denominators

The 384 earlier readings gave 67 offers in 59 requests. The installed policy tried 66, playing 17 and declining 49. One later alternative remained untried. Of the 128 transfer requests, 16 gave 17 offers, all tried. Five played and 12 offers were declined. All these totals stay fixed. All 84 proposals meet both thresholds after ceiling. Under the locked nearest-tick method 14 of 17 earlier deliveries and three of five transfer deliveries meet both literal minima.

| Group | Earlier offers | Earlier played | Offers moved | Deliveries moved | Transfer offers | Transfer played | Offers moved | Deliveries moved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Harpsichord | 35 | 11 | 6 | 3 | 7 | 2 | 1 | 1 |
| Organ | 32 | 6 | 0 | 0 | 10 | 3 | 2 | 1 |
| Exact internal timing | 26 | 6 | 0 | 0 | 8 | 3 | 0 | 0 |
| Earlier shift | 14 | 4 | 6 | 3 | 5 | 1 | 2 | 1 |
| Later shift | 27 | 7 | 0 | 0 | 4 | 1 | 1 | 1 |
| Return | 42 | 10 | 4 | 1 | 9 | 1 | 1 | 0 |
| Before tonic | 25 | 7 | 2 | 2 | 8 | 4 | 2 | 2 |

Groups overlap across instrument, timing and arrival type. The terminal chord is ineligible. The CSV also reports the exact first-release and last-attack phases relative to the arrival length.

## Method and limitations

With 960 ticks per quarter and a constant conductor rate `r` microseconds per quarter over the arrival, the required ticks for a positive minimum of `n` ms are `(n * 960000 + r - 1) // r`. Measure joint time from the later of the two moving attacks to the first principal lift, and final time from the last principal attack to its release. Check the integer clock numerators against `150 * 960000` and `100 * 960000` directly. The nearest-tick implementation can round down even though the written bound is a lower limit. The timing displacement remains the nearest feasible shift satisfying both bounds, the early chord, the continuing support and the quarter-slot displacement limit.

The harness verifies the sealed bde17aab1ec4 sources. A process-local replacement of the single rounding expression is restored after each test. It ran all 128 ordinary transfer calls under ceiling and compared them to the complete recorded locked calls. All 125 records without a modified offer matched completely. Transfer 76 retained its MIDI and only its proposal trace changed. The two remaining transfers had the differences shown above.

For the exposed panel it inspected the exact before-reservation and before-return snapshots, checked all candidates under both calculations against the 67 previously recorded identities, and compared the installed decisions. Every request with any candidate difference received two ordinary native calls. For identical inputs and identical ordered proposals the same deterministic outcome was inferred from the archived reading. No new performance was computed for those unchanged exposed cases. This comparison alone cannot establish a musical preference or provide an independent transfer test for the new threshold.

## Reproduce

Run in order from the repository root, using the original local R039 snapshots, the R040 installed replay, and the two locked transfer captures. One interpreter and one numerical thread run at a time. Temporary files remain under ignored local/round040/clock.

```sh
.venv/bin/python -IB pretrain/round040/clock/sensitivity.py
.venv/bin/python -IB pretrain/round040/clock/compare.py
.venv/bin/python -IB pretrain/round040/clock/report.py
```
