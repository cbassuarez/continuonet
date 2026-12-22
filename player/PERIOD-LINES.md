# Written lines behind the continuo reader

The historical component asks how a **single sounding part** continues. It learns from each encoded upper or inner line separately. It sees that part in the last bass interval, a proposed pitch in this one, and the direction of the next written bass. Its candidate may stay still, move inside this harmony, or reach an available pitch exactly on the next bass. The reader supplies the voice, the harmonic constraints and the hand checks.

**1,824 distinct written parts** contributed training windows. Of these, 1,118 are inner parts and 1,785 have at least one window with melodic motion. They come from 712 score files spanning 482 groups and 37 composer identifiers. A group can be a work, set, publication or example. The 255,184 bass-aligned windows are related observations, including 162,023 in inner parts, 83,853 that begin on an already sounding key, and 49,060 with interior movement. No part is labelled as the lead by an editor or player. Written onset proportions supply rhythmic shapes. The samples do not identify improvised keyboard choices, performed microtiming or fingering.

## Sources and weighting

| Training family | Score files | Window count | Share of fitted window weight |
|---|---:|---:|---:|
| Girolamo Frescobaldi, organ | 34 | 5,699 | 25% |
| Claudio Monteverdi, separate vocal parts | 14 | 6,365 | 15% |
| Il Lauro Secco, five-part madrigals | 20 | 6,536 | 18% |
| Josquin Research Project | 496 | 234,079 | 17% |
| Lusitano and Montanos, counterpoint examples | 148 | 2,505 | 25% |

The five shares are design choices. Within each family the contribution of a file is capped at 500 windows and of a composer at 5,000 before normalization. The total fitting weight is 50,000. The [score ledger](PERIOD-CREDITS.json) retains exact per-window weights, credits, archive revisions, SHA-256 checksums, and split assignments for all 983 contributing files. The adaptation joins written ties, segments voices, normalizes relative pitch and rhythm, and fits conditional distributions. Retain the source credits and terms. The combined adaptation is offered for noncommercial use under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

- Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier, [Fiori musicali, op. 12, 1635](https://doi.org/10.5281/zenodo.14984864), organ engravings by Gil Martinez, and [Monteverdi, Madrigals](https://doi.org/10.5281/zenodo.15003026). See their [2025 Scientific Data report](https://doi.org/10.1038/s41597-025-04976-z). The repositories specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) in the README and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) in the citation file. Both notices are retained here.
- E. Parada-Cabaleiro and colleagues, [SEILS](https://github.com/SEILSdataset/SEILSdataset/tree/eee8b937270fb116c9a785ee9d972ea9fec0ed3d), *Il Lauro Secco*, Ferrara, 1582. Unannotated Humdrum parts from the modern transcription. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Jesse Rodin, Director, and Benjamin Ory, Technical Director, [Josquin Research Project](https://josquin.stanford.edu/data-access-and-reuse/), accessed 21 December 2026. [Score archive](https://github.com/josquin-research-project/jrp-scores/tree/d0f3cc2199498879c9277fd25609a2f63b0bc092), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Excluded scores with separate rights notices or attribution conflicts, including every YEC or YEM entry. The ledger preserves individual source and encoding credits.
- Vicente Parrilla López, [digital counterpoint editions](https://improvisedcounterpoint.com/datasets), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). MusicXML from [Vicente Lusitano, ca. 1550](https://doi.org/10.5281/zenodo.17865922) and [Francisco de Montanos, 1592](https://doi.org/10.5281/zenodo.17842878) entered training. [Melchor de Torres, 1566](https://doi.org/10.5281/zenodo.17828789) supplied development examples. [Mateo de Aranda, 1535](https://doi.org/10.5281/zenodo.17839702) supplied test examples. Counts refer to actual usable GitHub files. A MusicXML file can divide or combine several printed examples.

## Model and checks

A smoothed interval model backs off through the previous three intervals available in the last figure and present line. It distinguishes the boundary from the interior. Further distributions predict whether the part stays, moves within the figure or moves into the next one, and the location of its first interior change. They use the pitch above the bass, the bass motion, relative figure duration and recent motion. The model transfers 927 written pitch and rhythm shapes supported by at least two score files. A new scale can change the interval sizes while preserving the diatonic path. The caller supplies actual figures, obligations and allowed next keys. The model does not infer a figure from a written sonority.

Each author of a counterpoint source, JRP score or SEILS madrigal belongs to one split. The two single-composer corpora use separate books, masses or independent pieces. Entire repeated parts are removed by transposition and proportional rhythm. Alternate versions, shared subjects and common formulas can still overlap. Development chose smoothing and history order. The sealed weights then scored 43,638 further windows from 170 files. The table gives mean test losses in natural log units, averaging the five family losses equally. Lower is better.

| Question | Simple comparison | With previous motion |
|---|---:|---:|
| Next interval, one recent interval versus up to three | 1.807 | 1.777 |
| Stay, move within, or land on the next bass | 0.704 | 0.608 |
| First interior onset in a moving part | 1.716 | 1.706 |

Pooled intervals by boundary or interior alone scored 1.939. For 21,283 eligible interval predictions with the same previous key, exchanging histories within a piece and line position raised mean family loss from 1.845 to 1.987. On Monteverdi the longer interval model scored slightly worse than first order, 1.897 versus 1.890. The first-onset model also regressed there, 2.653 versus 2.436. Across the first written parts alone it regressed from 1.823 to 1.846. Rhythm transfer is uncertain.

In 679 sampled mobile windows with a generic one-second budget and all destinations within a fifth, eight proposals covered the exact current pitch path 264 times, also its onset pattern 177 times, and the full path including the kind of exit 89 times. These checks describe a limited proposal bank. Whether the resulting playing connects remains a listening question.

## Calling the component

~~~python
from period_lines import propose
choices = propose(
    [60, 62, 64], 65, [64, 67], seconds=.82, bass=50, next_bass=52,
    scale_pcs=(0, 2, 4, 5, 7, 9, 11), relative_duration=1.,
)
~~~

The optional keyword `admissible(q)` tests a motion before shortlisting. It may read `pitches`, `times`, `release`, `kind`, `support`, `template` and `logp`. The predicate should leave the hand and history untouched. The plain answer always remains available. With room for three answers the best eligible inside and landing shapes both appear if available. Relative time 1.0 belongs to the next figure. Commit only the contacts actually played in this one. Use `mass` to compare activity choices within the returned list. `logp` is the mean pitch-transition score and contains no rate of movement.

The module and its adjacent `models/period_lines.json` are the runtime files. Score archives and regeneration programs remain in the training workspace.
