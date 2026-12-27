# A missing fifth at one instant

**All 304 ordinary arrivals eventually sound the complete chord.** Of 28 misses at the one-fifth probe, 27 have at least 80 ms of uninterrupted full support. Nineteen show a principal leaving and returning while the bass and both other upper keys stay down. The remaining nine include three delayed entrances, four early bass releases, one overlapping departure and one weak landing with ambiguous voices. On the approach side, four grips never sound together.

[Plan](PLAN.md) · [Captured fingerprints](capture.json) · [Counts and paired controls](metrics.json) · [Window and voice evidence](diagnostics.json)

The sealed R053 reader played the 32 [fresh](../../round053/fresh/README.md) jobs and all 96 [earlier R045 transfer](../../round045/transfer/README.md) jobs. The latter are exposed here. Four successful requested turns from R053 were replayed separately. All 132 calls passed MIDI keys, hands and MR09 with zero missing assignments or unresolved exact physical motions. Every R053 fresh MIDI digest and prior overlap measurement reproduced. Every one of 288 retained-seventh transitions has its actual crossing pitch, required directed ranks and at least one fifth coverage for each moving principal. No individual guide pitch was absent over a complete chord. That says little about when those keys meet.

| Panel and slot | Sites | Complete at 20% | ≥80 ms continuous | ≥150 ms continuous | Total ≥20% of duration | Never together |
|---|---:|---:|---:|---:|---:|---:|
| R053 approach | 64 | 42 | 61 | 59 | 59 | 2 |
| R053 arrival | 64 | 54 | 64 | 63 | 63 | 0 |
| R045 approach | 240 | 184 | 237 | 218 | 224 | 2 |
| R045 arrival | 240 | 222 | 239 | 230 | 233 | 0 |

## Which misses matter?

* **Supported departures.** All seven R053 misses at retained-seventh arrivals are on the fifth. Cases 1, 5 and 19 move by a semitone and return. In case 1 the 20% probe falls in a lift just before the second neighbor. The complete chord returns for 923 ms. Cases 21 and 23 make longer excursions with continuous bass and two-key support. The rising iv–V control 31 has an upper root neighbor. R045 has 13 further supported departures. These 19 are false alarms if the probe is interpreted as an omitted required tone.
* **Delayed formation.** In R053 case 11 the upper D and F♯ are joined by another D before A enters at 869 ms of a 1,304 ms arrival. Full support then lasts 357 ms. In rising iv–V controls 28 and 30, G♯ enters at 682 and 697 ms while the opening shape doubles B. The third ultimately sounds. These are long delays, distinct from neighbor returns.
* **Two parts leave at once.** R053 case 22 starts with 275 ms of full support. During B's 686 ms excursion, upper E leaves too. Both supports plus bass are together for only 80 ms of that excursion. The chord reforms for 30 ms and later 170 ms. A literal crossing key alone does not keep the landing stable.
* **Bass release.** R045 cases 32, 33, 36 and 37 release bass B at 326 of 1,920 ticks. The upper triad has 780–1,138 ms in total. The full four-note intervals last only 126–228 ms. Case 36 also has a fifth neighbor at the probe. Changing the neighbor alone would leave the bass gap.
* **Weakest landing.** R045 case 50, slot 5, sounds C in the upper part for 62 ms beyond the join. G is released at 214 ms and C returns at 591 ms. No complete chord follows. The middle two moving attacks have conflicting rank evidence, so a single-line neighbor account is unsafe. This is the only arrival under 80 ms, at 62.336 ms of 842.852.
* **Approach failures.** In R045 case 22 before slot 23, E4 ends at 741 ms, before B4 enters at 1,109 ms over G2. In case 95 before slot 23, D5 ends near 197 ms before E5 enters at 356 ms over F3. Neither 763 ever sounds together. The simple-sixth controls R053 25 and 27 similarly stagger the upper pitches. Allowing octave substitutions and extra upper notes rescues none of these four. Two more retained-seventh approaches overlap briefly, R053 case 5 for 47.932 ms and R045 case 0 for 63.129 ms.

The four paired R053 explicit turns have 339–446 ms of full support before the lift and 455–743 ms after reentry. Bass and both other keys remain through the 135–137 ms excursion. This is evidence of feasible placement on these examples. It gives no historical or listening preference.

**Next check.** Prioritize the two missing 763 overlaps and the 62 ms landing. Compare an earlier entry or longer support in the same intended part before changing its figure. Track initial formation, the other voices during departure and the return separately. Case 20 in R053 passes the instantaneous test despite only 335 ms of overlap in 1,754 ms. A single sampling tick can mislead in either direction.

## Method and replay

Times use integer performed tempo changes at 960 ticks per quarter. All windows are half-open. Complete means the written bass key and exactly the three upper guide keys. Continuous thresholds use the longest window. Total duration sums every disjoint window. A departure is classed as supported only with an identifiable same-rank principal on both sides, full windows before and after, and bass plus both other keys sustained across the absence. The stricter voice test excludes ambiguous allocations. The zero time in each window is the start of that slot. Numbering starts at zero. Thresholds are diagnostics, with no claim about perceptual salience. This is a local analysis of selected exercises with repeated keyboards and seeds.

Run these commands from the repository root in sequence. The first regenerates the ignored compact contacts in one process. The next two can replay directly from that capture. No reader or site changes.

```sh
.venv/bin/python -IB pretrain/round054/arrival/capture.py
.venv/bin/python -IB pretrain/round054/arrival/measure.py
.venv/bin/python -IB pretrain/round054/arrival/report.py
```
