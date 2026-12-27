# A falling semitone inside a phrase

**Diagnostic only.** On retained works outside training, the phrase detector proposed 26 positions from 53 descending semitone opportunities after first inversion. Seventeen proposals coincided with an editorial half-cadence mark. That is 65.4%, below the [fixed two-thirds requirement](PLAN.md). The player keeps its previous terminal and explicit choices. No input gains an automatic interior request.

## What the extra bass context bought

A 23-coefficient logistic layer estimates whether the editor marked HC at a primary fifth, including the possibility of a different close or no mark. Its additional inputs describe the preceding bass, and the next written attack, duration or intervening rest. All were known before realization. The head cannot see performed notes, assigned school, seed, local-region annotations, phrase-end marks, third quality or the eventual ornament. It uses the same home tonus throughout. The written third determines the V or v returned for inspection.

The broad decision includes all eligible interior arrivals on a root-position primary fifth. The narrow check additionally requires a physical semitone down after an editorial first inversion. This is a proxy for the plain sixth. It does not establish a particular upper-voice spelling or a retained seventh. Unmarked positions can still be cadential in performance.

| Reused work split | Works | HC / positions | Clock | Approach | Context | S01 | Hits / proposed / narrow |
|---|---:|---:|---:|---:|---:|---:|---:|
| Leave one training work out | 26 | 87 / 999 | .272 | .242 | .222 | — | 8 / 10 / 25 |
| Development | 6 | 17 / 187 | .307 | .270 | .260 | .274 | 4 / 5 / 14 |
| Test | 5 | 3 / 132 | .213 | .221 | .172 | .246 | 0 / 0 / 0 |
| Corelli Op. 3 | 12 | 36 / 544 | .223 | .155 | .141 | .165 | 12 / 14 / 20 |
| J. S. Bach suites | 12 | 54 / 774 | .227 | .242 | .243 | .249 | 0 / 2 / 12 |
| W. F. Bach sonatas | 3 | 9 / 122 | .313 | .351 | .321 | .330 | 0 / 0 / 2 |
| C. P. E. Bach keyboard | 32 | 72 / 762 | .295 | .331 | .337 | .329 | 1 / 5 / 5 |

Loss is binary log loss in nats averaged equally over works. Each training work was scored by a fit on all the others. The frozen S01 model already saw training works, so that comparison is omitted there. [Results](checks.json) include a constant prior, shuffled-label control, group reversals and exact narrow counts per work in the order opportunities, marks, proposals, hits. The loss advantage over the reduced approach head occurred in 17 of 26 training folds and 7 of 12 Corelli Op. 3 works. The context head lost to the clock across all three keyboard transfers. Only one of its seven keyboard proposals matched a mark. The combined outside set spans 26 work groups for the narrow check, 16 with a proposal. Of 27 abstentions, 13 were short, six moved to a neighbor or possible evasion, three returned directly to the tonic and five scored below half. The independent S01 test split contributes **no** descending-semitone evidence.

No eligible minor-quality fifth carries a positive mark anywhere in these tables. The model can preserve an expressly written minor third. These data cannot show when a historic player would have used one. The retained-seventh family is scored without a first-inversion flag and has no separate calibrated estimate. Further training would need directly verified examples and counterexamples in keyboard repertory. A lower threshold fitted to this result would require new evaluation material.

## Runtime and verification

Only [phrases23.py](phrases23.py) is needed for the portable diagnostic. It imports the standard library and carries the fitted parameters and decision gate. There is no sampler or separate player.

```python
from r023.phrases.phrases23 import predict, audit
trace = audit(p)
landings = predict(p)
```

The trace contains `rows`, `groups`, `gate`, `skip` and `landings`. A proposed position has passed structural screening and scored at least .5. A request also has to pass the population gate. With this fit, `gate` is false, all `requested` fields are false and `predict(p)` returns an empty mapping. Future accepted keys would be integer zero-based expanded bass events. Preserve explicit instructions including `pass`. Unknown keys and inferred bass decline. Unclear thirds, repetitions with conflicting thirds, weak beats, short arrivals, changes across cycles and direct tonic continuations are screened. The original terminal mechanism remains in charge of final arrivals.

[Native verification](native.json) compares two runs of the same packaged R022 player and seed with and without the returned mapping. All 15 pairs matched byte for byte. Both A♭–G thirds, 3.12 and the repeated ground also matched the four previously saved MIDI files. A returning bass that went back to E♭ had a held proposal of .602, while the same descent followed by the separate tonic ending was vetoed. Before E♭ the simple sixth scored .726 and the retained 763 scored .429 in either quality. These are scores for artificial contrasts. Their only claim is about the detector. There was no new listening test.

## Local reproduction

Use the [S01 source ledger](../../specials/CADENCE-SOURCES.md) and its exact split, with the additional keyboard archives identified in the [division study](../../specials/divisions/). The keyboard transfer uses the existing lowest-attacked key and editorial alignment code, excludes unknown ties and overlapping attacks, and groups related movements with the left-hand study. It processed 89 suite movements, nine W. F. Bach movements and 62 C. P. E. Bach movements. Four C. P. E. Bach files raised the extractor's skip condition. These archives and splits were already available to earlier studies. No new holdout was opened. Only counts, scores, checksums and fitted weights are kept here.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round023/phrases
.venv/bin/python -B "$D/fit.py"
.venv/bin/python -B "$D/check.py"
.venv/bin/python -B "$D/native.py"
```

The fit regenerates the marked section of the runtime and `checks.json`. The pure control suite runs against the saved parameters without third-party packages or private data. Native verification requires the frozen R022 package and four local comparison files.
