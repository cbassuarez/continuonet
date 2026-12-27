# Can the dance name predict the next top key?

**Keep the name out of the pitch decision.** On fresh upper attacks at consecutive pulse boundaries, the title made the prediction of a repeat or step worse in both meters. Removing transposed repetitions, comparing only single keys or restricting the question to the next downbeat did not rescue it. A useful result for future comparisons is the identification of three previously underused keyboard parts and a further named gigue.

[Source plan](PLAN.md) · [Movement and edition ledger](sources.json) · [Locked continuity test](CONTINUITY.md) · [Aggregate observations](counts.json) · [Held results](results.json) · [Metadata and extra control](audit.json)

## What is independent

The 3/4 comparison has five chaconnes by five composers and two passacailles by two composers. Lully appears in both. Each of six composer exclusions holds all of that composer's observations together. In 6/8 the primary comparison has two siciliennes and five gigues from a single Bach family. Withhold each whole movement in turn. BWV 1031 has conflicting Bach attributions across editions. It contributes no separate composer. These scores have been examined in earlier work. The test concerns a new feature on exposed material. There are no additional recordings.

| Additional or underused keyboard source | Part, counted from 1 | Scoreable bars with a fresh upper note | Interpretation |
|---|---:|---:|---|
| [Handel, Terpsichore](https://musescore.com/user/272961/scores/5078068) | 7 | 136 | Harpsichord in an ensemble. The earlier melodic comparison took oboe. |
| [Marais, Chacone](https://musescore.com/user/4887176/scores/5637839) | 2 | 220 | Harpsichord accompaniment. R028 already extracted some features here but compared first-part rhythms. |
| [BWV 1031, Siciliano](https://musescore.com/user/13620466/scores/4555661) | 2 | 36 | Two-staff Flügel below the recorder, a new upper-role check within a previously used work. |
| [BWV 815, Gigue](https://musescore.com/user/13172/scores/762891) | 1 | 120 | Gigue heading at MusicXML measure position 287, through 406. Another encoding is the same movement. The suite appeared in R027. |
| [BWV 1035, Sicilliano](https://musescore.com/user/13172/scores/897801) | 1 | 57 | Already evaluated in R033. Use measure positions 213 through 269. Upper staff may represent the melody. |

Measure positions are zero-based. Always take the first staff of the indicated part. Several Bach scores identify the two-staff instrument as Harp. Their upper staff provides only a keyboard proxy. R025's BWV 582 cutoff at the end of the first 168 complete measures excludes the fugue. In the Lully passacaille only 26 of 168 complete bars have a fresh key on the piano upper staff. This is a very small effective sample against the Bach organ score.

**Source search.** The local PDMX catalog has 254,077 entries. Of 222,820 with compatible license and path flags, a targeted screen of dance names, historical names, instruments and larger works selected 3,556 editions. The second metadata file confirmed CC0 or Public Domain Mark, matching ID, matching license URL, and no open dispute in each. The archive and member checks use the earlier [R025 extraction](../../round025/dances/sources.py). Twenty-eight XML entries failed structure or parsing checks. The broad heading search returned 357 candidates including 117 possible keyboard entries. The latter is a loose instrument or multistaff screen and includes false positives. No other 3/4 passacaille or independent 6/8 sicilienne was accepted from it. Remaining catalog entries are unsurveyed.

Jacquet de la Guerre's gigue in entry 5953288 is in 6/4. The keyboard-labeled RV 27 in 5852485 has only one staff and the work is already present as a line. A Goldberg variation marked al tempo di Giga is a tempo reference. Kosenko's keyboard passacaglia and Liszt's arrangement of Handel belong to later settings. The 16-bar [Arnold Giga](https://musescore.com/user/164600/scores/160431) serves only as a separate sensitivity. The metadata scan of eleven local DCML archives covered 554 records and 22 matching titles. Corelli's four are in 12/8. The two Couperin chaconnes are in 3/8 and both siciliennes in 12/8. The Bach gigue editions give no extra independent work beyond the five above. No DCML notes were used for the fit.

## Holding out the composer or work

At each of two adjacent pulse boundaries, find the highest sounding upper key and require a fresh attack on that key. A sustain alone fails. A newly struck identical key counts as a repeat. Predict distance of at most two semitones. This describes the upper contour and makes no assignment of individual voices. The baseline matches pulse position, single versus multiple keys at each boundary and presence of any intervening upper attack. The proposed grip size is assumed available to the planner. The title estimate shrinks equally toward the balanced pooled estimate. The [plan](CONTINUITY.md) fixes every comparison, aggregation and rejection criterion.

| Evaluation | Supported / eligible pairs | Pooled loss | Title loss | Swapped loss | Pooled → title Brier |
|---|---:|---:|---:|---:|---:|
| 3/4 composer held | 1,224 / 1,395 | .652 | .689 | .668 | .228 → .241 |
| 3/4 single keys | 569 / 617 | .609 | .620 | .611 | .209 → .213 |
| 3/4 distinct pulse pairs | 919 / 1,058 | .661 | .690 | .688 | .233 → .242 |
| 3/4 across barline | 411 / 483 | .695 | .730 | .695 | .250 → .262 |
| 6/8 work held | 1,130 / 1,181 | .712 | .761 | .713 | .258 → .275 |
| 6/8 single keys | 1,024 / 1,028 | .715 | .774 | .693 | .259 → .281 |
| 6/8 distinct pulse pairs | 396 / 424 | .718 | .769 | .722 | .260 → .278 |
| 6/8 across barline | 571 / 590 | .695 | .711 | .702 | .249 → .257 |

Loss is binary log loss in nats. Smaller values are better. The pooled estimate weights both titles equally during training and never looks up the test title to select a prediction. A post-hoc baseline ignoring training labels except for the common support screen gives loss .649 and .684, respectively. Each movement, composer and finally label receives equal weight within its group.

**3/4.** The passacaille forecast averaged .522 against .434 observed. Bach had 33/119 near moves and Lully 23/39. Both worsened under the title prior. The same happened to Lully's chaconne. On the two extra chaconne accompaniments, training on the five earlier keyboard works lowered Marais loss from .638 to .625 and raised Handel loss from .820 to .860. Nine of ten constrained label assignments gave a gain at least as large as the actual assignment. This small exchange check is descriptive. Requiring both training labels in the test keyboard role leaves zero matched observations.

**6/8.** Sicilienne loss rose from .723 to .823. BWV 1031 has 26/51 near moves compared with 8/64 in BWV 1035. Their mean sounding top keys across occupied boundaries are MIDI 63.38 and 77.13. That difference of more than an octave fits the risk of comparing accompaniment and lead writing. The two siciliennes lack any same-role held S contrast. Gigue loss barely changed from .702 to .700. Arnold's 20 eligible transitions improve from .820 to .791, with 14 near moves against a predicted mean of .409. A single external gigue cannot test both directions.

**What would change the decision.** Obtain independently credited keyboard realizations of both names by the same composers and in the same function, particularly additional 3/4 passacailles with active upper parts and 6/8 siciliennes with explicitly identified keyboard accompaniment. Preserve the part label and distinguish accompaniment from solo writing. More renderings or transpositions of the same examples would leave the missing composer and role cells empty.

## Reproduce

These scripts use screened local metadata and MusicXML. They require the earlier R033 local metadata screen. The first two commands regenerate the inventory. The remaining three replay the study from the saved selection. No player or site code changes.

```sh
D=pretrain/round050/sources
.venv/bin/python -IB "$D/catalog.py"
.venv/bin/python -IB "$D/credits.py"
.venv/bin/python -IB "$D/observe.py"
.venv/bin/python -IB "$D/score.py"
.venv/bin/python -IB "$D/audit.py"
```

The [parts helper](parts.py) accepts a set of edition IDs and yields the verified part, its label and R033-compatible measure observations in memory. Persisted outputs are metadata, grouped counts and summaries. The [PDMX release](https://doi.org/10.5281/zenodo.15571083) supplied the screened MusicXML editions. Individual licenses, source URLs and edition hashes appear in the ledger.
