# Does a dance name change the playing?

Under an identical clock, **43 of 48 trios produced the same notes and
lifts under all three names.** Five gave two different results. No trio
gave three. A separate experiment moving the permission to ornament from
one beat to another changed the upper attacks all eight times with the
complete left hand, its fingering and clock fixed.

## Controls on R024

[The plan](PLAN.md) describes the original C, D minor and F exercises.
Each has two statements and an ending, a fixed seed, and three quarters
per measure. Compare titles within 3/4 and within 6/8 separately. A fourth,
unspecified request checks whether the passacaille has any effect.
The [panel](emitted.json) and [contrasts](contrast.json) cover 432 initial
requests, including manual controls. All tests use the sealed
`1aad0e02855e` player, the ordinary continuo school and harpsichord.
The fixed clock enters through the R023 diagnostic technique at
`play.perform` before key placement. Every tempo message is checked.
The ordinary reader has no public constant-clock option.

| Among complete named trios | Fixed at 80 | Ordinary 80 with feedback |
|---|---:|---:|
| Complete / attempted | 48 / 48 | 46 / 48 |
| One, two, three distinct note sequences | 43, 5, 0 | 38, 7, 1 |
| Ornament proposal weights differed | 37 | 35 |
| Upper attacks or right-hand lifts differed | 5 | 8 |
| Pulse counts differed | 5 | 7 |
| Ornament kinds or placement differed, separately | 5, 5 | 7, 6 |
| Bass or left-hand support differed, separately | 2, 1 | 4, 3 |
| Planned grips differed | 1 | 3 |
| Right-hand bar ranges differed | 3 | 5 |
| Repeat profile differed | 5 | 7 |
| Cadence plan differed | 0 | 0 |
| Sound in approach or arrival windows differed | 5 | 8 |
| Tempo maps differed | 0 | 8 |

All three inputs share the same written score. The repeat profile compares
strikes at like ticks and pitches plus upper and ornamental counts in each
statement. Approach and arrival include the final stop. Under either clock
all 16 whole-bar F ground trios were identical. The D minor seed 241406
failed the literal figure coverage threshold in every natural 3/4 arm and
the natural 6/8 sicilienne. No substitution or retry.

Even an observer given the matched set, exact tick-level contacts and all
their labels could identify at most 53 of 144 fixed-clock requests, or
36.8%, by distinguishing those contacts alone under equal priors. The
ordinary ceiling is 55 of 138, or 39.9%. Chance is 33.3%. This is an
identity bound, with no blind classification or listening result.

The first fixed C difference at seed 241402 preserved all left contacts.
The sicilienne differed from the passacaille at tick 4813 and had nine
different upper attacks in place of eight. With natural feedback at that
same seed the chaconne and sicilienne coincided. The sole natural three-way
case was C in 3/4, seed 241405. It gave 115, 113 and 108 upper attacks
under passacaille, chaconne and sicilienne. All three clocks differed.
Holding the clock constant gave the same 108 attacks on every arm.

### Name handling

The effective MR05 style is `unspecified` for passacaille and passacaglia.
Its 96 comparisons against unspecified matched in every completed reading
or shared the same decline. Chaconne and sicilienne have separate learned
placement terms. The [opt-in alias test](aliases.json) compares exact
canonical strings. Correcting chacone, ciacona, ciaccona, siciliano and
siciliana changes the natural C result at 241405. In D minor 6/8 at
241406, mapping the Italian siciliana or siciliano to sicilienne turns a
successful generic reading into the same decline as the French label.
Retain original requests and disclose any normalization. No spelling
creates a new passacaille policy. This test gives no evidence of stylistic
equivalence across national traditions.

## Three editorial examples

[The offline helper](editorial24.py) returns three full performances from
the same player. Use the player directory as the working directory and
put this study directory on the Python path in a dedicated process.

~~~python
import reader, editorial24
for pulse, p in editorial24.triplet(reader, seed=241401).items():
    data = reader.verified24(p)
    ledger = reader.performance(p)
~~~

Each mask permits a free gesture on eight slots, all on the same chosen
beat. The baseline left hand enters as a proposal before solving. A sham
must reproduce baseline MIDI. Every resulting note, key constraint, clock,
score, left-hand attack, release and assignment is checked. Earlier
[mask-only trials](emitted.json) changed the bass releases in every
fixed-clock trio. All eight [matched repetitions](editorial.json)
preserved the full left hand and yielded three different upper lines.

| Eligible beat | Total upper attacks | Free contacts | MIDI SHA-256 prefix |
|---|---:|---:|---|
| 1 | 77 | 35 | 6360a69db623 |
| 2 | 72 | 25 | eae8e3b89aa2 |
| 3 | 81 | 46 | 4e183e0ebace |

Free contacts exclude ordinary placement, spreads and resolutions.
In the third take two carried spreads also receive inferred ornament roles.
The masks authorize opportunities. They do not force an ornament or forbid
its continuation. None of these three editorial choices is a dance label.

## Narrower score model

The [R022 evidence](../../round022/gesture/README.md) includes fourteen
title-screened recordings, twelve chaconnes and two passacailles. Only one
musician has both names, all in training. There is no matching sicilienne
or independent same-performer test. Five held recordings were previously
called chaconne. No recording fit here could validate all three titles.

Instead, [the learned tables](tables.json) predict where a single attack
or gap lies among three pulses, conditional on density. A secondary model
uses attacks inside each pulse. Each pulse gets two pseudocounts. Pachelbel
P.43 and Bach BWV 582 supply one training work each. BuxWV 159 in 3/4 and
161 in 3/2 test both names under one held composer, using three normalized
pulses. HWV 432 is in four and stays out. The two separate Couperin
chaconnes in 3/8 check transfer. Siciliennes in 12/8 have four compound
pulses. Reusing these studied editions adds zero independent works to the
project. A written attack is distinct from an improvised touch.

| Held score log loss, nats | Eligible bars | Title | Mixture | Flat |
|---|---:|---:|---:|---:|
| BuxWV 159 | 7 | 1.235 | 1.331 | 1.099 |
| BuxWV 161 | 32 | 1.358 | 1.313 | 1.099 |
| Couperin III | 40 | .750 | .681 | 1.099 |
| Couperin XIII | 34 | 1.076 | 1.020 | 1.099 |

The [full checks](pulse.json) retain both rotations, opposite-title tests,
sparse cells and exclusion counts. On held Buxtehude the mean title loss
of 1.296 beats the mixture's 1.322 but loses to flat thirds and one
rotation. Counting exact shapes once reverses even the mixture comparison.
The within-pulse model loses 1.100 to 1.087. Both automatic gates fail.
[pulse24.preference](pulse24.py) remains a diagnostic log ratio. It
abstains outside the tested names or when all three pulses agree.

[Original credits](../../../player/BAR-CREDITS.json) cover the CC0 PDMX
scores and [earlier studies](../../../player/SOURCES.md) the public-domain
Mutopia edition by Urs Metzger. The external score audit uses [DCML
Couperin concerts](https://doi.org/10.5281/zenodo.15027239) by Johannes
Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. Retain both
CC BY-NC-SA 4.0 in the upstream README and CC BY-NC 4.0 in CITATION.cff.
The adaptation extracts upper attack masks and summary losses only.

## Reproduce

From the checkout with the local R011 feature archives, Couperin score
archive and sealed R024 player, run sequentially. Per-request records
and matched MIDI stay in ignored `local/round024/style/`.

~~~sh
.venv/bin/python -IB pretrain/round024/style/fit.py
.venv/bin/python -IB pretrain/round024/style/emitted.py
.venv/bin/python -IB pretrain/round024/style/contrast.py
.venv/bin/python -IB pretrain/round024/style/aliases.py
.venv/bin/python -IB pretrain/round024/style/check_editorial.py
~~~
