# R022 · Opening a chord

**Hold automatic changes.** The hand-aware model predicts slightly better on ACoRD 005 and worse on 004. It saw only six descending sweeps in training. The three manual auditions isolate different ways to open a suitable right-hand grip, with a new fingering solution for each. Neither clock nor left-hand contacts move.

## Hear the direction

In the R022 native lab use **C major, 4/4, 78, one pass, Mixed, Florid, harpsichord, automatic timing, closing as in the key** with seed **71104**. Enter four whole notes C3, F3, G3, C3. The control opens with a nearly simultaneous grip. In Up the hand goes from the bottom of that grip to the top. Down reverses the order. The last option sweeps down, releases, then comes back up. The exact seeds and choices have no listening votes.

| Requested mode | First sweep in the control's register | First difference from control | Attacks | MIDI SHA-256 prefix |
|---|---|---:|---:|---|
| off or learned | Original | None | 21 | c454ccfdff2a |
| up | Rising | 18.067 ms | 21 | 769108c79282 |
| down | Falling | 18.067 ms | 21 | d4a9a54adb32 |
| rasgueado | Falling, returning upward | 18.067 ms | 24 | 51ce4ff4eef0 |

The first proposed seed, 71102, already has an MR04 D’Anglebert spread. The player preserves that commitment. Seed 71103 also has no free grip. The table gives the first passing pair under the [plan](PLAN.md). A♭–G in C minor at 76 with a 7–6–3 over A♭ and the third of G explicitly natural or left in the signature also accepts this demonstration on the **opening C**, leaving the cadence to MR09.

[Rameau’s 1706 and 1724 tables, discussed by Chloé Dos Reis](https://www.rameau2014.fr/content/download/6468/76595/file/Agrements_Rameau.pdf#page=5), distinguish a simple opening of a chord from a figured arpeggiation. [D’Anglebert’s accompanying practice](../../microrhythm/PLACEMENT.md) and the [MR04 study](../../microrhythm/MR04.md) provide earlier examples. The upper keys here are the three already planned. Neither an inserted passing pitch nor a special cadence is implied. The explicit 160 ms spread is an audition setting. The double stroke is a new **guitar-inspired keyboard experiment**. No claim about historical prevalence or timing follows from either.

## Run the isolated comparison

The two runtime files are [gesture22.py](gesture22.py) and [gesture22.json](gesture22.json). In the isolated R021 MR06 process after the original take has passed its own checks, call the following. Passing a dance name records context. It confers no permission to decorate.

~~~python
q = gesture22.apply(p, mode="up", seed=p["seed"], style="unspecified")
assert gesture22.digest(assess10.encode(q)) == q["gesture22"]["sha256"]
~~~

`mr06` preserves the source validation and digest. The new audit lives at `gesture22`. This is an isolated timing intervention on an already generated performance. Later generative decisions remain fixed. The base and all unrelated source models stay unchanged. The current `learned` arm reports predictions, including probabilities for compact and irregular contacts, and returns the original music. `off` is the control. The manual arms try the first feasible new opening and stop after one change.

Eligibility requires the intended grip, a single figure, three distinct fresh upper contacts spanning at most an octave, no competing line, hold coming in, or prepared cadence at the site. Each candidate is placed on the actual 960-tick clock, with its played order checked in the emitted MIDI. Failed proposals are discarded. The script solves continuous fingering again and runs the MR06 keybed, figures, motion, MR09 commitments and independent second validator. The double stroke adds three attacks and retains the original final releases.

[All 48 requests](checks.json) cover the contiguous seeds 71102–71109. Each successful source ran through five modes. No subsequent vote or release action follows from those checks.

| Prompt | Accepted source takes | Changed by each manual choice |
|---|---:|---:|
| Four whole notes in C | 8 | 3 |
| C–A–F–G ground, three passes | 7 | 0 |
| A♭–G major | 8 | 2 |
| A♭–G minor | 8 | 2 |
| Single short note | 8 | 0 |
| C phrase twice, additional diagnostic | 8 | 0 |

The original three-pass ground failed to demonstrate a sweep. Seed 71108 failed in the original MR09 route, and none of its seven successful controls contained an eligible opening. The initial test expected a change on this ground and failed. We retained the ground, recorded all rejections, and also tried the short phrase twice. All eight double statements also preserved the original playing. These guards limit use during active passagework.

## What the fit learned

The source is the [ACoRD dataset](https://hdl.handle.net/11234/1-5963), Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). Seven musicians each play five works five times. The project splits 001–003 for training, 004 for development and 005 for testing. No earlier studies, repeated takes, alignment variants or score extracts count as independent fresh works. See the [credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../../player/ACoRD-LICENSE.txt) for the source and derivatives, including gesture22.json.

All 175 takes enter extraction. The 5,706 eligible three-key groups overlap for at least 32 ms and lie close to a verified bass attack. A group with less than 48 ms spread is compact. For a directional sweep the keys must be strictly ordered with both gaps at least 8 ms. All other open groups retain their own irregular class. These are measured upper contacts. The recordings do not specify a physiological hand, an ornament sign or intent.

Training produced 2,675 compact, 661 upward, 6 downward and 93 irregular groups. The clock model sees written duration, recent tempo from preceding bass intervals and a downbeat flag. Grip adds register, distance above bass and two internal intervals. History adds the previous observed group within four bass positions and its spread. Controls include a fixed prior and labels shuffled within each take. Separate regressions estimate duration and the first gap's share within an actual sweep. Observations are weighted equally by work, musician and take, conditional on having an example. [Full counts, losses and gradient residuals](results.json) include all musicians and alignment sources.

| Measure, lower is better | Work | Fixed | Clock | Grip | History | Shuffle |
|---|---:|---:|---:|---:|---:|---:|
| Class loss, nats | 004 | .695 | .638 | .671 | .657 | .690 |
| Class loss, nats | 005 | .676 | .631 | .648 | .626 | .661 |
| Sweep duration MAE, ms | 004 | 28.43 | 28.20 | 29.14 | 28.23 | 28.42 |
| Sweep duration MAE, ms | 005 | 31.37 | 34.21 | 32.35 | 31.26 | 31.62 |
| First-gap share MAE | 004 | .140 | .138 | .152 | .156 | .151 |
| First-gap share MAE | 005 | .148 | .154 | .157 | .163 | .163 |

Only three of seven test musicians improved over both the clock and grip competitors. On fully aligned 005 examples, the history model lost to clock by .019 nat. The fixed time rival uses the training median by direction and splits the time evenly. Its first-gap prediction wins over history on both reserved works. All five automatic gates failed. No second tuning pass was made.

## Distinguishing dances

[The title audit and all predictions](dances.json) keep the two forms of evidence separate.

* **Chaconne and sicilienne.** Two of each in the DCML Couperin concert collection give 1,236 upper attack groups. We withhold one movement of each name at a time and predict a written ornament or grace by third of the bar. Same-title cross-entropy .509 compares with pooled .510. Only three of eight test movement and fold combinations favored same-title prediction. Both chaconnes are in 3/8 and both siciliennes in 12/8. Matching normalized duration and position after the primary test leaves 29 opportunities per movement. The apparently larger advantage (.457 vs .561) comes from just the seventh concert's sicilienne. The same-title model loses in all six contrasts on the other three works.
* **Chaconne and passacaille.** Fourteen of the 697 harpsichord tracks survived the title and identity checks. We exclude medleys, an ambiguous dual title, a variation set of uncertain internal boundaries and a possible duplicate. The existing train split has four chaconnes and only one passacaille. Four development chaconnes come from one musician. The held set includes four chaconnes and one passacaille. We collapse strong peaks within 50 ms and normalize each track's gaps by its own median. The four rhythm features measure short, long, contrasting successive and uneven gaps. No duration or absolute tempo enters the normalized centroid comparison. All five held tracks are called chaconne (balanced accuracy 50%). A median-gap-only rival misses all five. Restricting both training titles to Janine Johnson also calls all five chaconne. The peak detector itself can be sensitive to tempo, ornament density and recording quality.
* **Next evidence.** Acquire permission-cleared, separately identified movements with both chaconne and passacaille from the same musicians and traditions, and siciliennes plus other compound-meter dances. Reserve entire unseen works and performers including several of each title. Align named parts, bass returns and physical attacks. Match meter, speed, phrase duration, instrumentation and density before testing on the same anonymous bass and clock. One misplaced label currently changes a whole class's held result.

Couperin data derive from [DCMLab's concert editions](https://doi.org/10.5281/zenodo.15027239) by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. The [score audit](../../../local/rhythm/micro-05/score/README.md) preserves the README's CC BY-NC-SA 4.0 and citation file's CC BY-NC 4.0 notices. Per-recording credits, licenses and hashes are in dances.json and [the MR01 source index](../../../local/micro-data/scan-sources.json). The audio summaries use existing peak tables only.

## Scaling from real sources

[Bank census](inventory.json) compares the public lab, the R021 private trial and source manifests.

* The existing roll bank holds 2,910 gestures, including 1,998 three-key groups. Of our 3,435 training groups, 3,378 share source locations with earlier player positions. In the existing roll bank, 642 of our 661 ascending and five of six descending sweeps match the same take, first attack index, relative pitch order and measured offsets. The new representation teaches the choice alongside compact alternatives. It adds zero independent takes.
* Of 697 unique recording hashes, 695 were already in the earlier timing indexes. The current scan has 20,389 candidates. Its 3,614 high-confidence training detections come from 13 performers and include 1,217 exact matches to earlier training detections by track, attack, key sequence and gaps. The 9,355 exploratory training detections remain separate. Neither changing a threshold nor transposing a window creates an independent performer.
* The [CC0 VCSL](https://versilian-studios.com/vcsl/) manifest has 25 roots in each of four groups. Harpsichord attack and key return, 8-foot and 4-foot organ each map 25 roots across 51 keys. The older 21 local WAV files all share upstream blob identities with these roots. The FLAC cache totals 52,303,462 bytes, while the site's MP3 set totals 5,433,041 bytes, excluding the room. At the same mean sizes, 10× would be about 499 MiB FLAC and 52 MiB MP3. A 100× cache alone would be about 4.87 GiB. Seek genuinely different sources or repeated strokes first, preserve registers and releases, and fetch only required samples in the UI.

## Reproduce

From the model checkout with local authorized archives, native R021 trial, lab checkout, Python 3.14 and NumPy 2.4.2. The scripts use a single BLAS thread. `CONTINUONET_SITE` may select the site checkout. Per-contact training rows and the comparison fits go only to ignored `local/round022/gesture/`.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -B pretrain/round022/gesture/fit.py
.venv/bin/python -B pretrain/round022/gesture/dances.py
.venv/bin/python -B pretrain/round022/gesture/inventory.py
.venv/bin/python -B pretrain/round022/gesture/check.py
~~~
