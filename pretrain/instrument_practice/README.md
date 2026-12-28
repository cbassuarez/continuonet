# ContinuoNet instrument practice

The [harpsichord balance study](BALANCE.md) follows a fading chord member through the hand, the room and saved replay. [Hear the minor third in bar four](../../local/instrument_practice/balance/listen/64708/pedal-25-pair.wav) and [a finger returning after a pair in A major](../../local/instrument_practice/balance/listen/65445/73741-repeated-25-pair.wav). Both comparisons switch at 6.6 seconds.

The [meter and placement study](MIDDLE.md) follows one right-hand note through inference, the full hand check, playback and saved performance. It contains opposite timing changes in 6/8, a dotted figure in the 6/4 Loure and a separate correction to the bass viol’s memory for rests and held notes. A new adaptation failed its controls. Only the earlier phase table is in the optional trials.

The [bass viol sustain comparison](SUSTAIN.md) recovers longer recorded strokes, verifies the saved performance and follows a short noise in the D3 recording through the room. The [keyboard handoff](HANDOFF.md) checks whether the third is still audible under the next bass attack.

[Two strings on the final note](UNISSON.md) checks the tied fret, preceding dominant, available shift time and balance between two recordings of the same pitch. The opt-in study runs on 8850. The [five-D recording check](OUTLINE.md#what-carries-across-the-fourth-barline) follows the actual harpsichord sound into bar four.

The [second-string study](SECOND.md) checks what is sounding when the bow arrives and whether the hand can reach the next bass. The release fix runs independently. Moving double stops between eligible notes remains experimental.

The [pedal outline trial](OUTLINE.md) separates a change of figure from the choice of which chord member to renew. The [upper-course trial](INSIDE.md) uses a metrical timing fit to place an occasional re-entry on the same bow.

The [bass viol study](BOW_RHYTHM.md) tests a third and return or an upper-string reentry at the end of a long note that crosses a barline. A [sampler comparison](SLUR.md) follows the sound across changes of finger on the same bow. The [keyboard study](SPEAK.md) renews pitches of the chosen harmony at all four positive settings.

The [open-note study](PASSAGGI.md) tests a learned interval model inside the same keyboard reader. It includes separate tests of repeated pedals, isolated long figures, pulse and elapsed duration.

The latest [pedal-point experiment](PEDALS.md) studies upper voices over one continuous or rearticulated bass. The [R115 mount](../../dev/practice/TRIAL115.md) uses the learned harmonic transitions, paired dance pickups and a revised recorded viol release. The [meter experiment](CELL_SELECTION.md), [duration transfer](span_report.md) and [pedal timing model](pedal_pulse.md) include negative results that stay outside playback.

The original study has five goals. Train bass viol fingerings and bow strokes, differentiate the idioms of each instrument, give the instruments a common acoustic space, learn where rhythmic figures occur, and test which sustained notes invite more activity. The [plan](PLAN.md) separates these questions. The [local player](../../dev/practice/README.md) defaults to the sealed R106 checkpoint. Its numbered rounds, pending listening comparisons and production defaults remain independent.

## What the player does

[Repeated-bass contacts](pedal_contacts.md) measures early and delayed attacks separately from held keys in existing performed MIDI. [The Leonarda comparison](../../dev/practice/README.md#leonardas-opening-in-the-local-player) tests a local score change and a key-release rule. [The listening guide](../../dev/practice/LISTENING.md) keeps new recording suggestions separate from the training inputs.

[The projection](string_player.py) starts with the reader's chosen harmony and performed clock. It considers only available chord tones and keeps the bass pitch class. A phrase-level octave plan accommodates the range of a six-string bass viol. The instrument hand, elapsed time and bow state survive continuing requests alongside the reader's own history. A digest protects the combined state. The keyboard still supplies the proposal and its phrase history. The proposal cannot hear how a subsequent string reduction changed a chord.

| Instrument | Performance decision | Evidence and limits |
| --- | --- | --- |
| Harpsichord | R106 can change the spread of plucked attacks when a strain returns. An identical grip on a long opening pedal can release and renew one free key. | The pedal choice is an editorial rule during planning. Keyboard realization remains with the original reader. The practice room changes the early reflections and treble balance. |
| Organ | On an eligible return the right hand can move between prepared manuals at a verified lift. The lower parts keep their registration. | [Matched controls](../../dev/practice/forms.md) hold keys and times fixed and vary an earlier observation. The new manual choice is editorial. |
| D bass viol | Spend finite bow hair on one course or an adjacent double stop. A third and return can fit on the same bow. The earlier phrase can prompt lighter bowing, a different string or a stroke over the fingerboard. | [Hand and stroke model](VIOL.md), [recorded bank](viol_bank.md), [fingerboard strokes](TASTO.md), [returns](RETURN.md). The recordings identify the course for some strokes. Direction, timing and pressure are inferred. |

The teachers for selecting grips are explicit movement costs. See [HANDS.md](HANDS.md) for the held bass classes and matched-seed comparison. On the earlier catalogue the refit changed just two of 1,192 viol grips at the same pitches proposed by R106. The counts measure intervention. Player comfort remains untested. A particular playing style or hand may permit different retuning, barrés or positions.

## Duration in print and performance

[C. P. E. Bach on graces, §10](https://versuch.cpebach.org/v-html/part-I/chapter-2/section-4/I-2-4-p10.html) and [§28](https://versuch.cpebach.org/v-html/part-I/chapter-2/section-4/I-2-4-p28.html) give reasons to consider the value, the approach and the time available for a gesture. [Quantz on the siciliana, discussed in the Cini proceedings](https://www.cini.it/wp-content/uploads/2022/06/Atti-convegno-2007_compressed.pdf#page=151), warrants testing restraint. These are historical judgments about particular repertoires. They give no numerical rate for a bowed bass. The one-quarter multiplier in the sicilienne experiment is an editorial setting. The [two siciliennes and a Badinage](RESTRAINT.md) do not support applying that reduction to every type of written sign. The suggested regional dance exception remains open.

1. [Pretrain and adapt](fit_time.py). Learn from printed signs and their absence across 73 Couperin movements, with five collections held apart. Adding written duration helped predict marks in all five. Adapt to upper movement over single-harmony ACoRD intervals from works 001–003. Estimate pace from up to four *preceding* contiguous quarters, with a 750 ms starting estimate. The observed future length appears in retrospective diagnostics only. The same players can recur in the evaluation works, which have been examined in earlier studies.
2. [The first performance target failed](time.json). Only 17 of 2,591 and 41 of 3,853 held intervals met the broad mobility screen. On works 004 and 005 the joint model's losses were 0.03817 and 0.05891. Even shuffled training labels gave 0.03792 and 0.05776. Smaller is better. The [matched player panel](performance.json) kept placement budgets equal. The joint candidate changed a scheduled tuple on one of eight enabled draws. The disabled control was identical. This fit stays out of playback.
3. [Train on later contacts](DIVISIONS.md). Count renewals and steps after an opening chord. The earlier clock estimate plus beat position predicted those contacts better than the constant-rate rival in both held works. Adding written length to that fit made both worse. [Scores and coefficients](divisions.json) include a stricter test of repeated keys. A repeated key can simply continue a chord. These are proxies for activity, with no annotation of intentional historical diminution.
4. [Test an upper voice returning to its first key](TURNS.md). A new pretraining and adaptation check follows a three-note event more specific than renewal. The combined fit lost to a simpler clock estimate on both held works. Its parameters stay out of the player.
5. [Test the string decision](../../dev/practice/strings_test.py). Use the printed-sign model as a proposal and the clock coefficient of the renewal task as a relative adjustment around one second. This combination is experimental. It transfers keyboard evidence to string playing. Physical constraints and an undisturbed final resolution can decline the offer.

| Written quarters | Planned seconds | Any gesture | Of those, moving to a third and back |
| ---: | ---: | ---: | ---: |
| 1.5 | 0.8 | 288 | 202 |
| 1.5 | 1.5 | 386 | 274 |
| 2 | 1.5 | 410 | 291 |
| 3 | 1.5 | 445 | 315 |

The test holds one R106 opening proposal fixed, changes the notation or planned clock and uses the same 512 seeds per row at full ornament intensity. It uses an explicit 5/3 to keep the third sounding in the proposal during the window. The earlier unfigured exercise moved away from the third before the division. This makes the new totals unsuitable for comparison to the old lift-only counts. Each positive case issues one extra upper contact or two new pitches on the same course before the next bass. Every earlier positive remains positive when either duration increases in this probe. A one-quarter control has none. These are implementation checks, with no estimate of historical prevalence.

## Meter and negative examples

[The two-option fit](fit_meter.py) compares contiguous equal and dotted pairs with 12 observations of smoothing at each level. The training split contains 7,147 pairs and the five held collections 3,331. Among one-quarter pairs, 305 of 747 on quarter beats in 4/4 are dotted. Half a quarter later, none of 206 are dotted. At the start of the compound pulse in 6/8, 57 of 400 are dotted. The general-pair forecast uses meter, relative width, phase and downbeat, backing off for sparse cells. The title cue gave inconsistent gains.

[Condition on what is played](ATTACKS.md). A gap and an upper re-entry supply only one fresh attack. A moving third and return supply two. Even among two-attack gestures, the ordinary prediction overestimated dotted returns. A [second fit](THIRD_TIMING.md) using training collections to select the strength of a correction lost to a constant. The practice player keeps both specific gestures even. It records the general-pair forecast in the moving figure's trace for diagnosis. Written figures such as the new dotted groups in 12/8 retain their timing.

[The expanded study](CELLS.md) compares more competing subdivisions with equal weight per title. It includes reverse inequality and three- and four-attack figures. Its sample space is larger, so its denominators differ. This study remains offline. None of these observations licenses a ban across instruments or centuries.

## Reproduce

Use the existing local MR05 prepared data, the verified R059 contact inputs and the sealed R106 player. Run from the checkout. Fit scripts rewrite only the study's aggregate results. The preview reads the saved results directly without fitting. See the [player instructions](../../dev/practice/README.md) for installation and tests.

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/fit_time.py
.venv/bin/python -IB pretrain/instrument_practice/fit_divisions.py
.venv/bin/python -IB pretrain/instrument_practice/fit_turns.py
.venv/bin/python -IB pretrain/instrument_practice/compare_time.py
.venv/bin/python -IB pretrain/instrument_practice/fit_meter.py
.venv/bin/python -IB pretrain/instrument_practice/fit_cells.py
.venv/bin/python -IB pretrain/instrument_practice/fit_attacks.py
.venv/bin/python -IB pretrain/instrument_practice/fit_third_timing.py
.venv/bin/python -IB pretrain/instrument_practice/restraint.py
.venv/bin/python -IB pretrain/instrument_practice/fit_hands.py
.venv/bin/python -IB pretrain/instrument_practice/hands_test.py --forms
.venv/bin/python -B pretrain/instrument_practice/viol_gesture_test.py
.venv/bin/python -IB dev/practice/strings_test.py
~~~

## Research credits

The Couperin models adapt DCMLab's [keyboard studies](https://doi.org/10.5281/zenodo.14984598) and [concert collections](https://doi.org/10.5281/zenodo.15027239) by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. The source READMEs specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), while the citation metadata specify CC BY-NC 4.0. Preserve both notices, attribution, noncommercial use and share-alike terms.

Performance models and examples adapt [ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), under [CC BY-NC-SA 4.0](../../player/ACoRD-LICENSE.txt). Changes include extracting relative timings, identifying later contacts and training and evaluating probability models. See [player credits](../../player/SOURCES.md). The [recorded viol](viol_bank.md) has a separate license.
