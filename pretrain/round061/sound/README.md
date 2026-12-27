# How does a hand come back across the chord?

[Primary plan](PLAN.md) · [Spacing test](MOTOR.md) · [Playback criteria](PLAY.md) · [Recording hashes](sources.json) · [Model results](fit.json) · [Additional screen](TURNS.md) · [Counts](turns.json) · [Recording windows and credits](references.json)

A moving hand can turn on one key, restrike it, or group notes together. These operations sound different. The first detector addressed only successive single attacks and required a fresh onset at the reversal. Treating the result as an estimate of all arpeggiation would miss shared turning notes and simultaneous voices.

## Local recordings

The experiment used the existing V15 collection. There were 689 distinct file digests tagged harpsichord. The Magnatune credit exclusion left no sound on one item. There are 688 analyzed recordings, including 549 contributing usable triples. Recording, composition and musician are different units. The same music may recur. All these sources had been available in earlier studies. No synthesized take, user listening example or listener score entered the fit.

| Group | Catalogued | Eligible triples | Pitch agreement at all three | Isolated under the initial test |
|---|---:|---:|---:|---:|
| Booth, Johnson, McIntosh | 307 | 1,119 | 609 | 87 |
| Other Magnatune artists | 198 | 708 | 371 | 76 |
| IMSLP and Commons | 184 | 844 | 427 | 66 |

A broadband detector uses 20 ms frames sampled every 2.5 ms. Three increasing or decreasing strikes must fit within 240 ms and cover six to twelve semitones. Each strike needs its own harmonic match within 18 ms. At least two pitch estimates must agree. The harmonic clock is a second reading of the same selected sound. Its errors and selection are correlated with the first clock. The clocks agreed on three onsets before pitch screening in 5,311 cases. Shifting by 30 ms gave 1,409 or 1,645. Only the earliest nonoverlapping triples were used in fitting. The repeated-stroke search retained overlaps.

## Turns

Across all groups there were zero detected repetitions of the same three pitches in reverse with six consecutive attacks and 210–520 ms between starts. A bass attack in between, partial reattack, weak pluck, chord struck together or wrong pitch estimate can all break this test. A five-strike motion with a shared pivot is excluded by construction.

An [exploratory second pass](turns.py) allowed that shared pivot. It found **14** matching three-key reversals, five with every pitch corroborated. All five windows decoded cleanly up to a second beyond the gesture. Median gap in the five was 92.5 ms on the transient clock and 95 ms on the harmonic clock. There were also 12 possible returns over the same two keys with a fresh attack at the turn. Ten had four pitch agreements, with a median of 241 ms between starts and 149 ms between attacks at the turn. These could include written figuration. No detector assigned a hand, measured release or established that the entire chord was repeated. These overlapping, selected events cannot estimate how often to initiate a gesture.

Some useful listening windows in seconds from the start of the original local file follow. Times refer to attacks and omit the decay.

| Catalogue key | Performer and recording | Time | Observation |
|---|---|---:|---|
| i15_71668 | Stefano Ligoratti, Bach, Chromatic Fantasia | 15.561–15.971 | Shared pivot |
| i15_71651 | Stefano Ligoratti, Ballo del Granduca | 158.319–158.724 | Shared pivot |
| m15_cbooth-bachgold_29 | Colin Booth, Variation 28 | 15.359–15.734 | Shared pivot |
| m15_mcarlin-rameau_02 | Maryse Carlin, Rameau, La Livri | 61.794–62.106 | Shared pivot |
| m15_mcarlin-rameau_03 | Maryse Carlin, Rameau, La Venizet | 63.266–63.696 | Two-key return |
| m15_proosdij-baricades_02 | Hanneke van Proosdij, d’Anglebert, Prelude | 61.391–61.891 | Two-key return |
| m15_cbooth-bachgold_14 | Colin Booth, Variation 13 | 134.971–135.306 | Two-key return |

[Strict decoding](references.py) passed on 19 of 21 implicated files. Two Stella files gave MP3 decoder errors beyond their selected windows. Excluding the entire files leaves four strict pivots and nine strict dyad returns. The primary screen used the ordinary decoder throughout. Its coverage depends on successful decoding. Concentration by performer, acoustic coincidences between parts and the absence of key releases limit historical interpretation. [ACoRD measurements](../attack/README.md) explore the distinct question of actual repeated contacts. [Prior recording guide](../../round060/recordings/README.md) describes the longer arpeggiando passages.

## Timing models

Each musician gets equal weight, then each file and then each retained triple. The targets are log width and the fraction of the total occupied by the first gap. Ridge fits on travel distance, direction or previous spacing all missed at least one required comparison. For example, the signed-byte step model moves log-width error from .06259 to .06195 on other Magnatune artists but from .07672 to .07745 on IMSLP and Commons. Removing all 15 recording openings leaves the decision unchanged.

For a physically possible separated stroke, a pooled 16-cell distribution improved the energy score against the existing keyboard heuristic in both directions and both tests. There were only 9, 4 and 4 isolated downward observations after the timing gate. Just two artists contributed to each downward test. The stricter pitch subset also lost on one group. The primary screen assigns missing flanks one second of separation. Requiring a real observed flank on each side preserved all 9, 4 and 4 downward examples and 50, 41 and 30 upward examples. The minimum coverage remains unmet. **No new timing weights or automatic stroke decision were installed.** The last-three-attack model for continuous motion from R060 remains in use. The [new short strokes](../physical/README.md) are explicit keyboard gestures.

## Reproduce

Use the hash-pinned local audio and the project's existing licenses and credits in [SOURCES](../../../player/SOURCES.md). The [window index](references.json) records source links and license labels. No source audio, melodic paths or ordered strikes enter the player archive.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for stage in extract fit turns references
do
  .venv/bin/python -IB "pretrain/round061/sound/$stage.py"
done
```
