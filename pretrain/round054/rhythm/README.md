# Broken chords through a change of harmony

**A previous four-strike figure helps predict the next one.** A fixed half chance of keeping its rank order beat a fresh draw in all five contributing held groups. That result concerns already broken chords with a change of pitch classes. It does not estimate when to start breaking a chord, whether to repeat the figure for a whole bar, or how much two neighboring tones should overlap under the hand.

[Plan](PLAN.md) · [Full distributions](law54.json) · [Held tests](held.json) · [Secondary checks](sensitivity.json) · [Portable prior](rhythm54.json) · [Credits](credits54.json)

## What transferred

Use ascending ranks from zero. In **191 linked four-attack cells** from 32 training groups, the successor was a rotation of low–middle–high–middle 95 times. That family receives 72.0% probability with balanced composer and work weights, 56.3% when weighting works alone. Four attacks per quarter accounts for 170 cells, 93.3% and 87.5% respectively. Only the rate of four per quarter clears both the four-group and two-composer evidence thresholds. The frequencies reflect the measure grid and available lengths by construction.

| Four equal attacks | Raw successors | Work groups | Composers | Balanced mass before smoothing |
| --- | ---: | ---: | ---: | ---: |
| 0121 | 20 | 5 | 2 | 22.3% |
| 1012 | 29 | 10 | 2 | 20.5% |
| 1210 | 16 | 8 | 2 | 19.6% |
| 2101 | 30 | 10 | 1 | 9.5% |

All other individual shapes are exploratory, as is the one-composer descending phase. Bach's 30 training work groups together have as much weight as Scarlatti's two. Reversals at the outer keys account for all four phases in this table.

**Average negative log probabilities in nats per change**, lower is better. The frozen comparison mixes the learned marginal equally with the previous rank order. Uniform samples all linear shapes covering three keys with no adjacent repeats. The near-copy baseline copies 95% of the time and otherwise samples uniformly.

| Length | Split | Changes / groups | Uniform | Fresh marginal | Near copy | Half copy |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4 | Other catalogue groups | 39 / 3 | 2.890 | 2.528 | 1.475 | **1.330** |
| 4 | External composers | 6 / 2 | 2.890 | 3.710 | **0.778** | 1.142 |
| 3 | Other catalogue groups | 78 / 12 | 1.792 | **1.704** | 4.011 | 2.100 |
| 3 | External composers | 36 / 2 | **1.792** | 2.824 | 3.453 | 2.842 |
| 6 | Both tests | 0 / 0 | — | — | — | — |

Of the four-attack changes, 153 training and all 45 held also changed the lowest sounding pitch of the lower staff at the two starts. Fitting only on that stricter sample preserves the gain over fresh draws on both splits. Restricting both grips to exact triads leaves 41 training, 19 catalogue test and 5 external changes. The corresponding losses fall from 3.694 to 1.000 and 4.137 to 1.348. These subsets overlap. Two strict held samples with only two contributing groups each warrant caution.

## How far a wave can go

A [secondary test](SENSITIVITY.md) restricts both sides to the four rotations of 0121 and renormalizes their prior. Only **eight changes across two held Bach works** qualify. Within that selection the half-copy loss is 0.900, against 1.430 fresh and 1.386 uniform. Neither external composer offers a paired wave. The success of the full predictor on external composers comes from recurrence of other shapes. It gives no external evidence that these composers would choose the wave itself.

At **six attacks per grip**, the training scores contain 79 waves in 13 groups, 68 at four attacks per quarter. Fifteen changed grips in four groups sustain this motion without an immediate repeated pitch, 12 with a different lower floor. At eight attacks per grip there are 15 waves and only two sustained changes from a single group. Neither length has a sustained wave-to-wave change in a held score. Adding an octave to a three-key chord gives four six-attack links in two held works and none in fitting. The six-attack fan has ten training cells and no links on the original grid. Faster, eight-per-quarter waves yield only one training cell at length six.

These are nested windows. No summing across grids. Long continuation, octave extension, circular runs, fan, choice of register for the new start, repeated-cell reset, unequal attack times, hand overlap and rate limits are musical and physical design choices. Only the probabilities for the four-strike marginal were fitted. The 50% copy coefficient was fixed in advance. It differs from the 30.4% balanced exact-match frequency in the training data. No blind listening or native execution test enters these counts.

## Extraction and use

The [collector](scan.py) reopens the [R026 edition ledger](../../round026/banks/editions.json) and [archive reader](../../round025/dances/sources.py). Preserve R026 phrase exclusions. Keep known work numbers, exclude two arrangement-risk BWVs and leave Buxtehude and Rameau external. Of 157 editions in 114 groups, 92 groups were assigned to fitting, 18 to catalogue test by SHA-256 and four to external, including those offering no eligible pair. The source material was already exposed in other studies. These partitions isolate fitting of this specific law. All retained editions of groups contributing to the export carry the CC0 declaration in the local PDMX ledger. See the [upstream attribution](../../round026/banks/README.md) and [bundled source IDs](credits54.json). No new rights determination is implied.

Take the isolated upper staff only. Exclude ties, overlapping attacks, ornaments, graces and unclear notes. Require contiguous equal durations at the stated subdivision with one cell aligned to its own length from the bar start. Link immediately adjacent cells in one section on that grid. Count exact pitch-class changes across three actual pitches within one octave with gaps of at least two semitones and one gap of at least three. A bass change is an extra observation. Crossing a harmonic boundary can change only some keys. A printed staff identifies neither a performed hand nor an improvised embellishment.

The portable JSON contains ascending-rank strings mapped to smoothed probabilities in `contour`, quarter-unit attack rates in `rates`, and the prescribed `copy` coefficient. For a previous order x, predict y by adding one half if x equals y to half the marginal probability of y. Without x, use the marginal. Only the 18 four-note shapes receive five percent uniform smoothing. The export separates rate and contour. Repeating a shape with identical first and last keys or reusing a phase across a register change may require additional filtering. Such filtering changes the empirical distribution.

Rerun from the repository root with existing local PDMX archives. The second scan rechecks the original counts and compares loss with the serialized distribution.

```sh
D=pretrain/round054/rhythm
.venv/bin/python -IB "$D/scan.py"
.venv/bin/python -IB "$D/fit.py"
.venv/bin/python -IB "$D/bundle.py"
.venv/bin/python -IB "$D/sustain.py"
```
