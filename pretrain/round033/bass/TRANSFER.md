# R033 additional keyboard checks

This post-hoc comparison follows the lower-bass audit and the frozen R033 score results. Both new Siciliana scores remain external. Apply the official pulse extraction to the Handel Cembalo part 2 and Bach's upper staff only, within the bounds found above. Treat Handel's second Cembalo part 3 as a separate sensitivity. Never enter the recorder into either comparison. Use identical zero-based measure bounds on the concurrent parts. The onset class, conditional third, history truncation, cut handling, unique rows and weights follow the parent R033 code.

For each movement and each ablation, refit the frozen recipe without any music by the catalog composer. Verify held fits against the corresponding published R033 composer fold. Score the correct title and gigue swap, history, meter, title without history interaction, shuffle and the byte version. Compare loss and Brier per movement. Preserve both the full and distinct-rhythm results. A second part is no additional work. Neither test authorizes a change in player behavior.

## Result

**Do not promote the title-conditioned entry rule.** The correct Sicilienne label raises loss and Brier error over history alone on both upper parts. Swapping that label for gigue changes the most probable class on every one of the 127 eligible pulses. A strong response to a label can still predict the wrong rhythm.

| Held part | Pulses | History | Sicilienne | Gigue | Brier, history → Sicilienne |
|---|---:|---:|---:|---:|---:|
| Bach BWV 1035 upper staff, 6/8 | 88 | 1.256 | 2.117 | 2.141 | .671 → .953 |
| Handel recorder sonata, first Cembalo, 12/8 | 39 | 1.473 | 1.808 | 1.620 | .797 → .979 |
| Bach, distinct patterns | 24 | 1.374 | 1.982 | 1.705 | .738 → .943 |
| Handel, distinct patterns | 21 | 1.489 | 1.618 | 1.536 | .826 → .878 |
| Handel, second Cembalo, sensitivity | 38 | 1.492 | 1.436 | 1.984 | .813 → .794 |
| Second Cembalo, distinct patterns | 18 | 1.465 | 1.535 | 1.557 | .836 → .837 |

Loss is natural-log cross-entropy per eligible pulse. History includes position and the previous pulse's count, with no title inputs. The primary two-work mean loss rises from **1.365 to 1.962**. The second Cembalo's raw gain reverses when exact prior/current rhythm pairs at the same pulse position count once. Distinct rows are deduplicated in training and evaluation together. The byte-weight version changed no winning onset class in any test. Its largest absolute probability change across both heads and all three parts is below .0044.

* **Bach.** Of 88 pulses, 14 have no further attack, 48 have one before halfway, 26 at halfway and none later. The correct-label forecast assigns just .068 mean probability to early attacks and .305 to late attacks. Total predicted activity looks plausible at .868 versus .841 observed, yet the model puts it in the wrong part of the pulse.
* **Handel.** Counts in the same order are 15, 5, 1 and 18. The model assigns .472 mean probability to the midpoint occupied on only one of 39 pulses. The lower-role sensitivity gives 8, 2, 1 and 27.
* **Conditional third onset.** Bach has another onset after 72 of 74 first continuations. Log loss moves from .145 to .143 but gigue scores .142, and history wins on distinct patterns. Handel has three further attacks out of 24 opportunities. The correct label reduces conditional loss from .553 to .501 and improves distinct loss from .676 to .606. The full estimate still predicts .346 against .125 observed. Those are three events in a single short movement.

The [extraction](keyboard.py) uses the exact bounds and [source records](sources.json) from the [lower study](README.md). It reads the parallel measures by position and checks the measure numbers. Bar context starts empty at the movement boundary. Only aggregate pulse cells are retained locally. The [analysis](transfer.py) verifies all original hashes, recreates both heads in memory with the official code, then uses the portable decoder for both titles. All metrics for the eight excluded Bach entries and one excluded Handel entry matched the previous composer folds exactly, in both row sets. Each fold leaves **just one other Sicilienne work in its exact meter**. All 88 Bach pulse contexts and 29 of the 39 first-Cembalo pulse contexts had an exact meter, position and previous-count match under the correct label. The remaining observations rely on transfer across contexts.

These two movements are additional title observations in an already explored collection. The Bach edition's Harp designation and the Handel reduction give uncertain evidence of continuo performance. This is a post-hoc score transfer check. There are no new performances, player changes or listener outcomes.

[Complete aggregates](transfer.json) · [Frozen estimates](../results.json) · [Upper pulse extraction](../collect.py)

~~~sh
D=pretrain/round033/bass
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -IB "$D/keyboard.py"
.venv/bin/python -IB "$D/transfer.py" | cmp - "$D/transfer.json"
~~~
