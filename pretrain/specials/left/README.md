# The attack under the ornament

**Keep the keyboard placement model experimental.** Across the twelve suites by J. S. Bach it improved sign prediction on every suite. On Couperin's keyboard studies, the clock and register model did better. On the C. P. E. Bach collection the full model also lost narrowly. The separate concert bass model did well on Couperin's other concerts. A concert bass does not identify a keyboard hand. Nothing in either fit measures clarity by ear.

## What the hand has to preserve

At the end of Corelli 3.12 the bass G needs to lead into F♯. A lower auxiliary on G could anticipate that very arrival. The player should be able to decline an ornament even when the score model favors the site. In a different passage, a sign on C3 can leave its written attack intact, visit the lower neighbor briefly and return before the next written change. The three strikes of the *pincé* in [d’Anglebert’s table, row II, first example](https://ks15.imslp.org/files/imglnks/usimg/8/82/IMSLP110970-PMLP43812-D%27Anglebert_-_Pieces_de_Clavecin_(1689).pdf#page=6) supply a possible reading. Its use, pitch spelling, timing, upper-hand clearance and release belong to the playback experiment.

**Only 17 keyboard training attacks carry a single mordent sign.** All are MusicXML [mordent](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/mordent/) with the vertical line. Seven occur in Bach's [Capriccio BWV 992](https://musescore.com/user/4792/scores/4150561), six in the [Sarabande of Partita III](https://musescore.com/user/4887176/scores/5585386) and four in a [keyboard setting of a Lully overture](https://musescore.com/user/4887176/scores/5604350). The Lully file's 49th encoded measure has B♭2–C3–D3 with the sign on C3. The surrounding eighths frame a quarter. This is a training observation and the smoke-test example.

Those 17 signs span MIDI 48–62 and written durations of 0.5, 1 or 1.5 quarters. No single mordent occurs among the 3,717 keyboard training attacks below C3. Two occur among 6,719 held attacks below C3, both in Bach, the BWV 811 Allemande and BWV 813 Gigue. A lower limit at C3 is a conservative playback choice. The predominance of short, higher occurrences gives little warrant for extrapolating to a long, low shake.

## Corpus

The [source manifest](sources.json) pins six DCMLab archives and 31 screened PDMX members. One PDMX file has a backward time jump before a measure and is excluded. A total of 333 files contributed 70,312 attacks across 126 groups, with 828 signs or grace hosts. The groups include related movements. They are units for splitting and weighting, not 126 independent performances.

| Role | Source | Files | Groups | Attacks | Marked | Single mordent |
|---|---|---:|---:|---:|---:|---:|
| Fit | Scarlatti, available K.1–30 | 23 | 23 | 4,382 | 30 | 0 |
| Fit | W. F. Bach sonatas | 9 | 3 | 1,721 | 27 | 0 |
| Fit | PDMX keyboard editions | 30 | 19 | 13,492 | 52 | 17 |
| Development | Scarlatti, available K.31–60 | 21 | 21 | 4,894 | 39 | 0 |
| Test | J. S. Bach English and French suites | 88 | 12 | 19,019 | 133 | 33 |
| Test | C. P. E. Bach keyboard | 64 | 32 | 11,188 | 51 | 29 |
| Test | Couperin, L’art de toucher le clavecin | 7 | 1 | 479 | 30 | 1 |
| Separate fit | Couperin concerts 1–10 | 65 | 10 | 10,296 | 314 | 50 |
| Separate development | Concerts 11–12 | 11 | 2 | 2,063 | 81 | 3 |
| Separate test | Concerts 13–14 and Parnasse | 15 | 3 | 2,778 | 71 | 1 |

The keyboard fit uses 19,595 attacks. Seventeen of 45 training work groups contain any marked attacks. The PDMX selection includes the two keyboard partitas split over multiple movements, other works by J. S. Bach, Couperin, Daquin, Froberger and the Lully arrangements. It retains one edition of each chosen work, with a visible sign or grace somewhere on either staff. The XML instrument label may say piano. Some editions spell out figures, which can lower the apparent sign rate. Bach training works differ from the test suites, so this is a transfer across works, not a composer holdout. The held works have appeared in other studies. The development and test partitions were not used to choose a parameter or revise this fit.

Use the bottom staff only. Require a visible single fresh pitch lower than all other sounding voices through that value. Exclude ties including heads, simultaneous lower notes, competing lower voices, upper crossings, doubtful offsets and encoded staff moves where known. The lower staff remains a proxy for the hand. A rest, excluded intervening attack, branching repeat, ending change or written discontinuity breaks context. Repeats stay folded. All positions use rational quarter values through the join. The extractor cross-checks 76,343 lower-staff DCMLab chords against the engraving XML by pitches, voice, encoded measure, order, grace tag and final articulation. It reads all XML symbols, including combinations hidden by the final tabular articulation. Three DCMLab movements with separate trill spanners were left out. The eighth Couperin prelude and Scarlatti numbers above 60 remain excluded.

Of 99,155 lower noteheads in the inspected movements, 19,232 are chord or simultaneous entries, 5,318 overlap another lower pitch, 2,195 are excluded on the tie check, 1,483 cross or coincide with the upper part, 521 have unclear notation and 94 have ambiguous beat position. Exclusions are counted only on the first failed test. All 333 reduced bass lines differ after transposing the first pitch to zero and scaling durations to a common starting value. This test does not rule out shared phrases.

The broad trill group contains the 23 keyboard training [inverted mordents](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/inverted-mordent/) without a vertical line, 30 trill signs and two short trills. The grace group counts visible grace hosts without a separate ornament. Turns, combinations and multiple signs go to other. No keyboard training example landed in other, so its nonzero probability comes entirely from smoothing. The ensemble model has 50 single MuseScore `ornamentMordent` signs, kept separate. See the [SMuFL symbol inventory](https://www.w3.org/2021/03/smufl14/tables/common-ornaments.html). A digital subtype identifies a mark in that edition. The label does not prescribe fingers, auxiliary direction in every tradition, attack count or speed.

## Results

The [plan](PLAN.md) fixes the splits, controls, predictive test and budget. Two ridge-regularized logistic fits estimate any sign and then family given a mark. The clock control knows register, duration, dotting, bar length and beat position. The rhythm model adds adjacent durations. The full model adds directed intervals and local contour. Only written neighboring attacks are available. No artist, inferred future choice, identifier or realized ornament is a predictor. Each work contributes at most 600 attacks in fitting weight. Loss is mean negative log probability in natural units, first by work group, then by collection. Family loss includes only groups with marks.

| Held keyboard collection | Constant | Clock | Rhythm | Full | Shuffled | Full vs clock, groups improved |
|---|---:|---:|---:|---:|---:|---:|
| J. S. Bach | .04501 | .03612 | .03272 | .02969 | .04441 | 12 of 12 |
| C. P. E. Bach | .02400 | .02409 | .02282 | .02415 | .02397 | 13 of 32 |
| Couperin | .31148 | .25662 | .26479 | .28646 | .29846 | 0 of 1 |
| Equal collection mean | .12683 | .10561 | .10678 | .11343 | .12228 | 1 of 3 collections |

The family loss fell from 1.08471 to .96807 on keyboard. The sign decision failed the main test. Even after matching duration within movement, the full model put the marked attack higher in only 20.4% of C. P. E. Bach pairs, against 83.9% on the J. S. Bach suites and 56.7% on the Couperin treatise. A single within-movement shuffle scored 63.1% averaged across those collections, above the full model's 53.7%. The shuffled model's aggregate log loss was worse. Removing PDMX raised conditional family loss to 1.44065 and removed every direct training mordent. Removing W. F. Bach lowered family loss to .82390. The 39 Scarlatti development marks all belong to the same broad family. Sign loss improved there from .03584 to .02577, with marks in just four work groups.

In the separate ensemble test the full model improved on the clock in each of three groups. Sign loss fell from .12449 to .10453, family loss from .53941 to .37493. Duration-matched ordering was 81.3% over 4,968 dependent pairs. Only one test mark was a single mordent. This result applies to concert bass notation. See [all comparisons and source-level reversals](checks.json).

## Use and reproduce

From the repository root with Python 3.14, the public checks and inference need only the standard library.

~~~sh
.venv/bin/python -B pretrain/specials/left/check.py
~~~

~~~python
from pretrain.specials.left.policy import score, clock_score, ensemble_score

# Written MIDI key, quarters, offset in the bar, bar length, neighbors and their values
p = score(48, 1, 3, 6, prev=46, nxt=50, prev_d=.5, next_d=.5)
~~~

The three functions read `weights.json`, `clock.json` and `ensemble.json` respectively. Each returns probabilities for plain, mordent, trill, grace and other. A missing neighbor means a break. These are probabilities of notation. None of these functions inserts notes. The separate playback code decides eligibility.

To rebuild privately, supply the exact DCMLab ZIPs with filenames from the manifest and PDMX's original `mxl.tar.gz`. The extractor verifies archive SHA-256 and Git revision. The two Couperin ZIPs used commit roots, the others main-branch roots at the manifest revisions. Repacked GitHub archives with different root names will fail the byte check. The optional `--pdmx` extracts only the named and checked members. Omit it if those numbered MXL files already exist. The original research machine has the pinned archives and individual MXL files in the default locations. Use a fresh output folder for reconstruction.

~~~sh
D=pretrain/specials/left
P=.venv/bin/python
DATA=local/specials/left
mkdir -p "$DATA/reproduction"
"$P" -B "$D/extract.py" --data "$DATA"
VECLIB_MAXIMUM_THREADS=1 "$P" -B "$D/fit.py" --data "$DATA" --out "$DATA/reproduction"
"$P" -B "$D/check.py" --data "$DATA"
cmp "$D/weights.json" "$DATA/reproduction/weights.json"
cmp "$D/checks.json" "$DATA/reproduction/checks.json"
~~~

Training uses NumPy 2.4.2. The private check independently replays all development and held losses from disk, verifies input identities and checks every reduced-line fingerprint. Numerical byte identity can depend on the BLAS and Python build. No scores, audio or private reviews are required for inference.

## Credits and terms

The DCMLab collections are by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. See [their Scientific Data report](https://doi.org/10.1038/s41597-025-04976-z), [J. S. Bach](https://doi.org/10.5281/zenodo.14996489), [W. F. Bach](https://doi.org/10.5281/zenodo.14997133), [C. P. E. Bach](https://doi.org/10.5281/zenodo.14996326), [Scarlatti](https://doi.org/10.5281/zenodo.14992884), [Couperin keyboard](https://doi.org/10.5281/zenodo.14984598) and [Couperin concerts](https://doi.org/10.5281/zenodo.15027239). The Couperin sources include Les Éditions Outremontaises © 2005 and 2006, Pierre Gouin and Tom Schreyer. Retain the edition and annotator credits in each linked repository's metadata. The upstream citation files specify [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) and repository READMEs [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The score adaptations and weights retain the attribution, noncommercial and share-alike terms.

Phillip Long, Zachary Novack, Julian McAuley and Taylor Berg-Kirkpatrick provide the additional MusicXML material in [PDMX](https://doi.org/10.5281/zenodo.15571083). The original catalog marks the selected scores CC0 with no license conflict. The [manifest](sources.json) gives each edition, source link, archive member and checksum. Adaptations for both collections include reading the notation, filtering ambiguous notes, aligning symbols with lower attacks, forming contexts, fitting coefficients and testing predictions. The input editions remain with their original sources.
