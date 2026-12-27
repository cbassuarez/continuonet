# R056 · Given the same attack count, which beats get an upper attack?

**Keep the dance name out of this placement decision.** The title helped all five chaconnes and four of five gigues, but worsened both passacailles and both siciliennes. In the latter pair, the upper staff attacked on the second pulse in 31 of 32 supported BWV 1031 bars and 30 of 49 BWV 1035 bars. Of the 20 times it withheld an attack, 19 continued to sound. For a player, withholding an attack and lifting the hand are different decisions.

[Protocol fixed before counting](PLAN.md) · [Edition and part ledger](editions.json) · [Results by work](results.json)

## The keyboard comparison

Take a complete written bar with an upper attack on the downbeat and at least one other attack. Match on **exact meter, pulse index and the total number of distinct upper onset instants**. Predict a fresh upper attack exactly at beats two and three in 3/4 or at the second dotted quarter in 6/8. A fresh chord counts once, tied continuations and grace signs add nothing. Exclude repeat boundaries, incomplete bars and uncertain ties. This measures allocation of a given total. A live player could only use that total if it had already committed a budget.

| Title | Scored / eligible pulse decisions | Attack / held only / silent | Pooled | With title | Opposite title | Ignore labels | Brier pooled → title |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chaconne | 1,146 / 1,184 | 951 / 176 / 19 | .456 | .398 | .514 | .422 | .146 → .126 |
| Passacaille | 64 / 278 | 52 / 9 / 3 | .473 | .571 | .426 | .421 | .150 → .185 |
| Sicilienne | 81 / 87 | 61 / 19 / 1 | .358 | .387 | .346 | .362 | .100 → .113 |
| Gigue | 512 / 594 | 473 / 28 / 11 | .285 | .250 | .268 | .290 | .074 → .067 |

Loss is mean negative log probability in nats, lower is better. A constant half scores .693. Average decisions per work, then works per composer, then composers per label. The counts are raw. Within each training cell, the pooled estimate gives the two titles equal weight, then shrinks one quarter of the way to .5. The title model blends that estimate equally with its own training rate. The label-free estimate averages composers directly with the same one-quarter shrinkage. Every comparison requires both labels in training at that count.

* **3/4.** Hold out the whole composer. The two passacailles support each other only at four, five and six attack instants per bar, accounting for just 32 of 139 eligible passacaille bars. BWV 582 had 29 fresh attacks on 40 scored pulses, Lully 23 on 24. Matching instrument role within the remaining training set left no two-sided support.
* **6/8.** Hold out each movement of the single Bach attribution group. BWV 1031 is an accompaniment part. BWV 1035 may carry the lead. Most gigues are two-staff editions labelled Harp. Removing shared uploaders left zero scored gigues. Matching roles left zero scored siciliennes.
* **Controls.** After keeping a given exact onset pattern once per work, title loss rose from .596 to .731 for passacaille and .542 to .656 for sicilienne. Predicting a fresh attack strictly inside the pulse also worsened both. Enumerating all 21 whole-work title assignments per meter, 16 of 20 scoreable triple and 16 of 21 compound assignments had at least as large a gain as the real assignment. Support varies with the assignment. These are descriptive ranks. A subsequent control averaged the two title predictions to match their exact shrinkage while cancelling their difference. It also beat the named passacaille (.485) and sicilienne (.358).

## How far did it travel?

The [screened local editions](../../round050/sources/README.md) yielded 39 movement selections in 38 editions, 2,769 qualifying bars out of 3,434 examined. The fourteen primary movements provided 731 triple and 681 compound bars. A separate Arnold gigue supplied eleven qualifying bars, all one onset pattern. The 24 first-part selections include **twelve movements outside the R033 main inventory**, among them three Corrette gigues, Mouret, Mattheson, Leclair, Pachelbel and violin movements from BWV 1001, 1004 and 1006. The Handel recorder sonata was already checked in R033’s supplement. Each work stays in one fold per meter. The two BWV 1004 movements belong to different meters and never train each other. The two anonymous sicilianos count as one provenance group. No independent performance recordings enter this study.

| Test | Title | Works scored | Scored / eligible | Pooled | Title | Opposite title |
|---|---|---:|---:|---:|---:|---:|
| Keyboard estimate on 3/4 first parts | C / P | 6 / 1 | 1,404 of 1,702 · 54 of 54 | .364 / .314 | .294 / .289 | .397 / .247 |
| Keyboard estimate on 6/8 first parts | S / G | 3 / 6 | 75 of 76 · 204 of 243 | .336 / .467 | .400 / .343 | .227 / .624 |
| Other first parts, 6/8 only | S / G | 3 / 6 | 58 of 76 · 213 of 243 | .147 / .254 | .070 / .207 | .089 / .231 |
| Other first parts, 12/8 only | S / G | 2 / 3 | 54 of 132 · 183 of 315 | .616 / .197 | .783 / .120 | .623 / .170 |

Remove the test composer and uploader from training in all four rows. The first two rows use only keyboard training. In the last two, train anew within the instrument set and exact meter. The 6/8 result on first parts is promising but narrow. The sicilienne evidence comes from Purcell and the anonymous group. With equal shrinkage the label-neutral comparator scores .079 for S and .214 for G. On distinct onset patterns the opposite title narrowly beats G (.254 vs .257). The result also reverses for S in 12/8. Visée’s guitar passacaille is the only independent triple P and favors the opposite prediction. None establishes how a continuo player should divide a chord.

A stronger next test needs active upper-staff passacailles and keyboard siciliennes with independently credited editions matching the other title in the same instrumental role. More seed draws cannot fill those cells. The [R050 history](../../round050/history/README.md) separates the two-onset accompaniment description from a prescription for density. The [R054 delivery audit](../../round054/behavior/README.md) explains why a score result would still need a separate check on the hands. No player, deployment, timing or UI change follows from this comparison.

## Reproduction

The [PDMX release](https://doi.org/10.5281/zenodo.15571083) supplied the verified CC0 or Public Domain Mark MusicXML editions. The ledger records URLs, labels, heading cues, zero-based half-open movement bounds, part, license and digest. The scripts require the R050 local metadata and archived PDMX file. The [reader](observe.py) checks metadata, approved license, archive and member digest. It stores counts and whole-sequence duplicate checks in `local/round056/dance/`. There were no identical full sequences. The [evaluation](evaluate.py) retains training membership and exact support there. [Checks](check.py) independently verify pulse boundaries, ties, simultaneous attacks, omissions, work and source exclusions, scores against chance and the decision.

~~~sh
D=pretrain/round056/dance
.venv/bin/python -IB "$D/observe.py"
.venv/bin/python -IB "$D/evaluate.py"
.venv/bin/python -IB "$D/check.py"
~~~
