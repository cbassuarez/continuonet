# What the upper staff does after a busy bar

The previous bar helps predict the next bar's **attack density** and
**movement inside a pulse** in these scores. In 3/4, after a bar with
one to three attacks and no early withdrawal, the estimated chance of
an interior attack in a pulse is .437. After a bar with more than six
attacks and no early withdrawal it is .811. Both estimates use the
complete PDMX training bank.

**No title-specific rule passed.** Compare chaconne with passacaille in
the same meter, or sicilienne with gigue in the same meter. The named
distributions fail at least one required test in every case. The reader
can use an explicit example from one movement for a controlled probe.
Do not infer a dance, a particular tradition or approval from that probe.

## What transferred

The [plan](PLAN.md) fixes the comparisons. The [held results](results.json)
exclude each entire catalog composer in turn. Separate DCML Couperin
movements never enter training. Each cell below gives mean cross-entropy
in nats, lower is better. The previous context comprises attack count
per pulse and whether the preceding upper staff fell silent early.

| Prediction | Meter alone | With context | External meter | External context |
|---|---:|---:|---:|---:|
| Density, four classes | 1.140 | .849 | 1.040 | .879 |
| Any new interior attack per pulse | .629 | .548 | .652 | .611 |
| Withdrawal before barline | .171 | .138 | .280 | .281 |
| Dotted against equal subdivisions | .537 | .573 | .646 | .725 |

For density and interior attacks all 14 held composers with scoreable
observations improved. The corresponding full multiclass Brier losses
fell from .626 to .478 and .438 to .366. Discarding repeated adjacent
written shapes leaves losses of .944 against 1.113 and .595 against
.645. The held density comparison covers 2,812 bars in 28 works, with
902 otherwise eligible bars lacking an unseen-composer meter match.
The analogous interior comparison covers 8,266 pulses. Source transfer
includes 15 movements from **one** other composer.

A [stricter replay](review.json) applies the portable minimum of two
contributing composers. It retains 26 held and 13 external works.
Combining shared editors and all catalog nearest-neighbor groups
transitively with composer still lowers PDMX loss from 1.171 to .888
for density and .647 to .564 for interior attacks.

A second check removes the association between earlier context and
the next observation, preserving each test work's and meter's marginal
frequencies. This is the exact expected score under reassignment within
those groups. It was added after the main comparison.

| Target | Held intact | Held reassigned | External intact | External reassigned |
|---|---:|---:|---:|---:|
| Density | .8453 | 1.0957 | .8772 | .8585 |
| Interior attack | .5622 | .6247 | .5977 | .5958 |

The intact assignment beats reassignment in 22 of 26 and 20 of 26
PDMX works. Only four of thirteen and six of thirteen Couperin movements
favor it. The improvement against meter alone in that source can partly
reflect the overall activity of the movement. Keep both actions diagnostic.
Direct transfer from chronology to playing remains open.

## Dances at equal meter

In the following checks both labels must have training support at the
same previous context. Loss is averaged within each work, then within
each composer. The title estimate starts from the context prediction
and shrinks toward it. Swapping the two title distributions checks
whether the direction of contrast transfers.

* **3/4 chaconne and passacaille.** Adding the name changes density
  loss from .857 to .851 on ten chaconnes and from .917 to 1.053 on
  three passacailles. None of the three passacaille composers benefits.
  On the two Lully examples the name helps density in the chaconne
  (.862 to .799) and hurts in the passacaille (.918 to .991). One
  upper staff is a keyboard reduction and the other a vocal line.
  The same-role restriction leaves no supported held passacaille in
  the paired check. Matching only the catalog's approximate title
  language leaves both titles but raises density loss from .977 to 1.056.
* **6/8 sicilienne and gigue.** The named prediction helps dotted-group
  loss for gigues (.779 to .585) and slightly for siciliennes (1.157 to
  1.141). Sicilienne Brier loss worsens from .894 to .907. Only two
  labeled siciliennes have this meter. The PDMX fuzzy title index
  groups both together. Holding out the entire cluster removes every
  supported sicilienne contrast. Requiring the same catalog title language
  also removes the contrast.
* **12/8 sicilienne and gigue.** The PDMX training pool includes just
  one sicilienne here. Holding it out leaves no same-meter example of
  its name. Gigue-side gains cannot settle the other direction.
  The two Couperin siciliennes are separate external checks.

The table gives raw counts across retained sources, without reweighting.
Dotted and equal are exact onset patterns. Every other pattern is
ineligible for that comparison. A large proportion computed from a
handful of patterns is particularly unsafe to transfer.

| Name and meter | Bars | Pulses with an interior attack / all | Dotted / equal | Early withdrawals / sounding bars |
|---|---:|---:|---:|---:|
| Chaconne 3/4 | 1,439 | 2,238 / 4,317 | 134 / 1,055 | 26 / 1,289 |
| Passacaille 3/4 | 358 | 521 / 1,074 | 6 / 132 | 5 / 330 |
| Sicilienne 6/8 | 46 | 74 / 92 | 14 / 12 | 2 / 43 |
| Gigue 6/8 | 660 | 1,208 / 1,320 | 13 / 542 | 15 / 654 |
| Sicilienne 12/8 | 57 | 169 / 228 | 29 / 65 | 1 / 50 |
| Gigue 12/8 | 330 | 1,146 / 1,320 | 0 / 909 | 10 / 318 |

## Data and rights

[The source ledger](sources.json) records edition and file identifiers,
rights, catalog links, movement families, role and approximate language of
the displayed title. These are catalog labels, with no independent claim
about a disputed attribution or original instrumentation. Language means
wording or spelling of the title, never a composer's nationality.

* [PDMX](https://doi.org/10.5281/zenodo.15571083), Zenodo record 15571083.
  The local catalog contains 254,077 entries. A broad search of title,
  song name and subtitle returned 164 candidates. Exclude 26 license
  conflicts. From the rest retain 20 titled movements for this study,
  including two separately counted Stefani arias. Four additional
  editions serve as duplicate checks. The other 114 include conflicting
  captions, variant arrangements, anonymous and generic dances, and
  unrelated geographic uses of Sicilian. Add 18 separately identified
  gigues. Of the 38 distinct PDMX movement groups, 33 have CC0 and
  five Public Domain Mark. We check the license URL in both catalog and
  original metadata. No new archive was fetched.
* [Couperin concerts](https://doi.org/10.5281/zenodo.15027239), Johannes
  Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. Preserve
  both [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
  in the README and CC BY-NC 4.0 in CITATION.cff. The separate validation
  includes two chaconnes, two siciliennes, two gigues and nine sarabandes.
  The combined research descriptors retain these noncommercial terms.
  The portable estimates use PDMX alone.
* The adaptation extracts upper-staff onset counts, written silence and
  within-pulse ratios. Several works appeared in R011 or R024. New
  measurements of an existing work add no new composition. The bank
  includes **53 movement groups and 4,530 accepted written bars**,
  comprising 12 chaconnes, five passacailles, five siciliennes, two
  arias, 20 gigues and nine sarabandes. The two arias are labeled
  separately in 4/4 because the subtitle alone cannot demonstrate the
  intended dance. The actual fit uses 36 PDMX movements and 3,894 bars.
* Each of the four excluded editions overlaps its retained family
  in a transposition-invariant eight-bar window. The overlap counts are
  179 for Pez, 88 for BuxWV 159, four for BWV 1031 and one for BWV 582.
  No two retained sources share such a window. Shorter or differently
  scored quotations can survive. Related works stay together by composer.
  A second check groups all flagged catalog neighbors and editors as well.

## Streaming representation

[Collection](collect.py) reads only selected members in memory. For each
edition count attacks on staff one of the first part, in written order.
Simultaneous notes give one attack position. Ignore graces, keep the
duration of a tie continuation but omit its attack. Exclude incomplete
bars and ambiguous MusicXML ties. Stop the BWV 582 edition after the
first 168 complete bars, counting ambiguous tie bars toward that limit
before rejecting them. No fugue bars may replace rejected measures.
Break the history across meter changes, rejected bars and repeat signs.
Do not unfold repeated sections.

[The compressed bank](counts.gz) contains only two lists of integer
count vectors per movement. Each row is a meter, previous-context code,
four density counts, two interior-attack counts, two withdrawal counts
and two dotted counts. A binary pair is ordered false, true. A minus
sign means no contiguous earlier measure. Otherwise the first character
is the density class and the next is y, n or ? for withdrawal. The
`unique` version drops repeated adjacent pairs of written shapes. Neither
edition contains score excerpts, note sequences or pitches.

Density classes are zero attacks, at most one per pulse on average,
more than one through two, and more than two. Withdrawal means at least
a quarter pulse of silence before the barline among sounding bars.
Binary subdivisions compare positions 0 and 3/4 against 0 and 1/2.
Compound subdivisions compare 0, 1/2 and 2/3 against 0, 1/3 and 2/3.
Pulse units follow the written meter. An exact written duration cannot
specify a physical key release or the timing of an ornamental gesture.

## Portable estimates

[The fit](fit.py) gives equal weight to composers, works within composer,
then eligible observations within work. A uniform pseudo-work stabilizes
the meter prior. Each narrower distribution uses two prior equivalents.
The runtime requires two contributing composers for any multi-work
estimate. It reports `None` where a meter lacks support. In particular,
3/2 is available only for an explicit BuxWV 161 example.

~~~python
import dance25

last = dance25.previous('3/4', attacks, releases)
prediction = dance25.predict('3/4', last, style='passacaille')
single_work = dance25.exemplar('buxtehude-buxwv159', '3/4')
~~~

Pass attack and release offsets in written quarters relative to the
preceding bar. Include releases of already sounding notes, exclude notes
that have yet to enter, and clip future endings to the barline. An
executed spread can inflate density compared with a simultaneous written
chord. The helper counts equal instants together. It never looks ahead
for planned rolls. Output gives `density` probabilities, `renew`,
`withdraw`, `dotted`, support counts and the basis of each prediction.
`dance25.exemplars()` lists the 18 descriptive source choices. These
estimate raw frequencies for one work with at least eight opportunities,
independent of previous context. They can differ strongly within a title.

## Reproduce

From the model checkout with the local credited archives, run sequentially.

~~~sh
.venv/bin/python -IB pretrain/round025/dances/credits.py
.venv/bin/python -IB pretrain/round025/dances/collect.py
.venv/bin/python -IB pretrain/round025/dances/fit.py
.venv/bin/python -IB pretrain/round025/dances/review.py
~~~

The first exploratory metadata pass used a large decompression buffer
and peaked at 215 MiB. The final streaming metadata and MusicXML passes
measured 26.4 and 50.7 MiB. Private catalog material remains in ignored
`local/round025/dances/`. Only [dance25.py](dance25.py) and
[dance25.json](dance25.json) are needed inside a diagnostic package.
No live player files, UI or release changed in this study.
