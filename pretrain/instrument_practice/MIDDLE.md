# Where should the middle of three attacks fall?

## Before fitting

I want an active harpsichord grip to acknowledge the beat when it renews a key. Hold the outer attacks fixed. If a long–short pair makes sense at one start but fits poorly a fraction of a beat later, I want to hear the difference without a new pitch, a second bass or a change of speed. Preserve good inequalities. The ear can distinguish a misplaced accent, an idle grip and another circuit of the same chord. Test the accent here. A count of moving notes can reward filling every space, and a contour score can reward irrelevant melodic activity. Keep those two decisions separate.

The earlier [timing study](CELL_SELECTION.md) observed no change to playback. Use a choice available before a finger lifts. Given two planned outer attacks, and exactly one attack between them, predict its written position. Use fresh upper staff onsets in the prepared MR05 rows. Simultaneous voices count once. Keep the offsets of partial bars. Exclude ambiguous ties, off-grid and overfull positions. Restrict to three consecutive onsets in one measure and segment with a total width of 3 to 12 sixteenths. Include every other interior position in the denominator. The observation is about attack spacing. A rhythm with the same onsets could be written with rests, sustain or overlaps.

Use the more restrictive practice split. Omit Concerts 1–4 and the eighth prelude. Fit on keyboard titles 00–07 and Concerts 5–10. Keep Concerts 11–14 and Parnasse separate as recurring diagnostics. Use the [local source definitions](../../local/rhythm/micro-05/score/README.md) and [DCMLab terms](README.md). Pretrain on triples outside a sustained bass, then adapt to triples with the same lower pitch sounding across all three attacks and marked held at both later onsets. This proxy can miss bass changes between observations. No timing from listening examples, post-training families, the reported pedal or presets may choose weights or thresholds.

Compare conditional logistic choices using width and ratio alone, adding the strength of the candidate beat, then where the two intervals begin and end within the meter. Compare a phase shuffle within meter and width, and a title-family adjustment. All learners get one unit of mass per title, 16 Newton steps with a fixed quadratic penalty of .2 per parameter for pretraining and 1 for adaptation around the pretrained weights. Use seed 42017. Score negative log probability averaged over titles then collections. Include held losses for both stages, sample sizes, alternatives and reversals. Give no absolute bans or claims about modern music.

Use leave-one-training-collection-out comparisons to pick the simplest prediction within .01 nats of the best among beat, phase and style, each before and after adaptation. Require it to beat width, shuffled phase and uniform in those folds and on the average held sustained-bass loss, and beat width on at least three represented held groups. Only claim an advantage for adaptation or for style if it also beats the simpler nested predictor on the held average. Otherwise withhold that addition. Do not tune on held losses. Test an on-beat vs off-beat 3 to 1 at one quarter, the reverse and equal spacings and compound grouping. Hold the timing study if it globally suppresses the long–short pair.

If predictive checks pass, test only a single existing isolated contact between two upper entries in an unencumbered harpsichord grip. Preserve planned pitches, chord duties, roll order, strength, total attacks, next hand and clock. The first change must have at least threefold odds over the original and improved support relative to the width predictor, with no more than one sixteenth of motion. Require three titles and two collections for the placement context. Leave short and fully masked readings alone. Use the first delivered change in a fixed order of original exercises at seeds 73500–73699 for a labelled audio comparison, and keep all attempts. If no change reaches playback or the physical checks fail, do not promote. Keep this experiment outside the shared player and pending reviews.

## Decision

Withhold the new model. The [pretraining and fine-tuning run](fit_middle.py) extracted 3,672 windows from the seven training collections, of which 447 had the same held lower pitch at both subsequent attacks. Printed simultaneities count once. Held collections supply 145 more sustained examples from 18 titles. The same score locations recur in other practice studies. These are diagnostic losses on score data, with no listener labels.

| Collection | Sustained | Width | Phase | Style | Style after adaptation | Shuffled, adapted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c11 | 36 | 1.6840 | 1.0376 | 1.0947 | 1.2065 | 1.7260 |
| c12 | 17 | 1.5517 | .4413 | .3997 | .5692 | 1.9400 |
| c13 | 9 | .6237 | .1393 | .0828 | .0854 | .1968 |
| c14 | 7 | .4095 | .0985 | .0531 | .0408 | .1190 |
| Parnasse | 76 | 1.2929 | .9936 | .9692 | .8949 | .9850 |
| Average | 145 | 1.1123 | .5420 | .5199 | .5594 | .9933 |

The adapted style model won among intended predictors on inner folds, with .4720 loss. Its shuffled-phase rival scored .4700. In particular, leaving the keyboard collection out produced loss 1.5410 compared with .8443 shuffled. The held average was worse after adaptation than before. Both failures matter for keyboard transfer. I stop this fit here. The [full results](middle_report.json) include controls, coefficients, probes and source hashes. Run `.venv/bin/python -IB pretrain/instrument_practice/fit_middle.py` from the checkout. The script writes a deployable file only after all conditions pass.

## Separate playback check of the previous score table

I want to find out whether the already pinned [cell timing model](CELL_SELECTION.md) can change actual rhythm in the stable grip. The earlier transfer tried to find competing complete melodic gestures. Here I use the **existing** two-attack table with a third fixed onset delimiting the second interval. It was trained on distinct adjacent printed pitches. This transfer to onset spacing is experimental because overlapping keyboard contacts are possible. The failed model above contributes no weights, calibration or scoring targets.

Use the same reader, sampler and hand with only one isolated existing contact eligible to move. Collapse no rolls. Require three separate grid attacks away from neighboring rolls, different adjacent pitches, all in one grip within one written bar, a represented spacing and target, at least three training titles in two groups at that phase, threefold predicted odds for the new placement and at least 1.5 times the odds from meter alone. Test the two-attack alternatives equal, 1 to 3, 3 to 1, 1 to 2 and 2 to 1. A half-quarter is the maximum displacement. Keep a minimum 200 ms separation and a same-key reset. Preserve every other onset, bass, duration of the lift, clock, original harmony and final hand by checking the actual result. Reject any failed change as a whole. Common 4/4 beat placements of the dotted eighth are a control. A predicted rhythm alone cannot establish audibility.

Check the first changed issued reading in order of seed 73500–73511 and meter 4/4 then 6/8 on original long basses, using full activity at 58 beats per minute. Repeat the fixed inputs at zero. Inspect the first eligible 4/4 displacement separately if a 6/8 reading changes first. The 73580–73583 dance inventory is separate, with no updated timings in those forms at this stage. No new blind question.

## The same F in two parts of a 6/8 beat

Listen to the [downbeat group](../../local/instrument_practice/middle/listen/62548/compound-72-61483-then-62548.wav), then to the [group crossing the beat](../../local/instrument_practice/middle/listen/62548/compound-offset-61483-then-62548.wav). In both, the second reading starts at 5.8 seconds. The harpsichord plays at 72 BPM and three-quarter activity. On the beat, F4 waits 403 ms longer, closer to the lower A. Starting two thirds of a dotted beat later, the F comes 458 ms earlier, leaving more air before the answering B. Each comparison keeps the outer notes in place. The two examples have different surrounding notes and seeds.

In [common time](../../local/instrument_practice/middle/listen/62548/common-61483-then-62548.wav), B3 arrives 270 ms earlier, just on the beat. The group begins a sixteenth before that beat. The two nominal eighths become a sixteenth and a dotted eighth. The [phase checks](../../dev/practice/placement_checks.py) also keep a dotted eighth and sixteenth beginning on beat two, while favoring even notes when that same pair begins an eighth later. The table estimates how well an alternative fits a position. It supplies no universal prohibition on dots or direct evidence about a modern genre.

The [fixed panel](../../local/instrument_practice/middle/965e11c2f4bc/panel.json) had one changed performance in 24 active requests and zero in 24 off. [An exploratory panel](../../local/instrument_practice/middle/965e11c2f4bc/slower.json) had four changes in 16 for 4/4 at 38 BPM, four in 16 for 6/8 at 72 BPM. Both the seeds and activity changed as well as tempo. These counts cannot isolate tempo. All nine changes moved the earlier release of the same key with its new attack. Other releases, attacks, pitches, fingers, registration, bass and clock stayed in place. A forced failure of the hand check returned the complete earlier reading. The organ and explicit hand, light and silence controls bypassed the trial.

The [Play and saved take links](../../local/instrument_practice/middle/listen/62548/urls.md) and [room checks](../../local/instrument_practice/middle/listen/62548/comparison.json) cover the three contrasts and an unchanged 58 BPM 6/8 control. All 265 contacts per version matched the native schedule. The unchanged control differed by at most one 16-bit sample step. I can hear the placement changes, particularly the space before the B. Musical preference is open.

## A dotted pair in a returning dance

The [original Pavane and Loure inventory](../../local/instrument_practice/middle/strains/summary.json) covered eight performances, 32 strains and 2,929 contacts at seeds 73580–73583. Of 1,122 overlapping groups of two to four attacks, only 24 had direct timing support. Ten had alternatives at the selected odds. Four started from pooled, unnamed shapes. The six named cases all touched a gesture edge. None of the interior opportunities cleared those checks.

The [separate experiment](strain_placement.py) considers the first or last two attacks of an existing division. It uses the written position, holds the neighboring gesture in place and lets the reader inflect a newly even pair before the physical check. A literal midpoint originally caused the reader to regroup all five notes. The final trial keeps this check active. Each proposal must survive the complete AABB reading, including the seed, chord membership, fingers, bass, clock and subsequent sections. It runs only on single complete harpsichord readings of 6/4 loures and 2/2 pavanes. Outer repeats, signed continuations, other styles and instruments, explicit masks and the viol's keyboard proposal bypass it.

| Where | Written spacing | Issued movement | Right hand |
| --- | --- | --- | --- |
| Loure 73581, second A, 62 BPM | 1 to 3 becomes even | G4 from 26.507 to 26.676 s | E4 to G4, fingers 4 to 5 |
| Loure 73583, first B, 73 BPM | 3 to 1 becomes even | D5 from 48.546 to 48.339 s | F♯5 to D5, finger 5 reused |

[Listen to the second A](../../local/instrument_practice/middle/strains/listen/63814/Loure-73581-61483-then-63814.wav) and [the first B](../../local/instrument_practice/middle/strains/listen/63814/Loure-73583-61483-then-63814.wav). The second reading begins at 6.6 seconds in each pair. In the first B, listen for the high D after F♯ at 3.046 seconds, then at 9.439 seconds. It comes back sooner and leaves more space before the low D, which still enters at 48.734 seconds in the full performance. The nominal dotted eighth starts one third into the dotted half beat. Of 19 supported pairs at that width and phase, all 19 were even, from only three training titles. The same 6/4 table includes dotted pairs at other phases. In 4/4, it saw 214 dotted pairs in 505 one-quarter windows on later beats and none in 184 starting halfway through a beat. These counts describe the score sample.

Both changes survived [Play and saved replay](../../local/instrument_practice/middle/strains/listen/63814/urls.md). The [room measurements](../../local/instrument_practice/middle/strains/listen/63814/comparison.json) compare all 1,089 contacts per version including the unchanged 73580 control. The control waveforms differed by at most one 16-bit sample step. Before the changed F♯ release in 73583 the otherwise identical passage had a residual of at most three sample steps, −121.52 dBFS RMS.

In each case the preceding release and this onset were the only changes to the sound schedule. Nominally even pairs still have performed inflection. The second move leaves 63 ms to move finger 5, above the reader's 49 ms minimum for that distance. This is a model check. Human comfort remains untested. A separate offer in the second A of 73583 would have altered another held F♯ and was rejected. [The full trial](../../local/instrument_practice/middle/strains/trial.json) records the unsuccessful Pavane offers too. All four Pavanes and two Loures kept the original schedules.

The [combined mount](../../local/instrument_practice/middle/6a1dc5aeab3f/issued.json) reproduced all eight outcomes. Forcing the complete physical check to decline restored both original Loures. The five-D exercise at every amount and both B-flat controls kept their earlier [handoff](HANDOFF.md) schedules. This is a regression test. No new pedal repair or listener preference follows from it. An eligible binary form can take up to four extra readings. Keep this transfer experimental.

## Holding the seed fixed

I replayed all five audible changes on the combined mount, first with the original position, then with the meter alone, then substituting probabilities for a different part of the beat at that width. Only the two timing policies saw the substitution. The reader retained its original meter and score throughout. I kept the alternatives and training support fixed. [All five original hashes](../../local/instrument_practice/middle/6a1dc5aeab3f/phase.json) matched the recorded trials. Removing phase restored the control in every case, as expected from the requirement that phase improve the odds.

The more informative check is the replacement. Exchanging the downbeat and two-thirds probabilities in 6/8 withdrew **both** F4 changes. In 4/4, substituting an on-beat estimate for the three-quarter displacement withdrew the B3 change. In the first B of the Loure, moving the probability estimate from one third to two thirds of the beat retained the dotted eighth and sixteenth. In the second A, substituting the downbeat for a later beat still moved G4. Both positions had support for that change. These [comparisons](../../dev/practice/phase_withdrawal.py) show what the decision used on the selected examples. A musician may prefer either placement.

## Which bar the bow remembers

The old viol counter advanced on a sounded downbeat. A held note or silent downbeat could move the remembered accent to the wrong bar. The [new counter](bow_bars.py) uses the elapsed written quarters from the start of the strain, the pickup phase and the meter. A note belongs to its attack bar. Every rest still advances the written position. A signed continuation started on the older counter retains it until the chain closes.

In [20 exercises](../../local/instrument_practice/middle/7594c904fcbf/bars.json) the old counter disagreed with the independently counted bar at 150 of 641 grip positions. The new one matched all 641. Sixteen echo decisions changed and six readings changed playback data. Three changed dynamics only. In the other three, one or two upper-course reentries disappeared. The keyboard proposal, bass clock and chosen grip pitches stayed intact. Both versions resumed, and the bridge refused altered history. The [catalog run](../../local/instrument_practice/middle/7594c904fcbf/catalog.log) scheduled and reloaded 16 AABB dances and one ABACA rondeau with 69 sections and 34 returns.

The archived [71102](../../local/instrument_practice/middle/7594c904fcbf/presets-71102.json) and [71107](../../local/instrument_practice/middle/7594c904fcbf/presets-71107.json) requests include five pickup forms each. Every grip already had a sounded onset at each necessary barline. All 2,682 grip positions matched the written count, and all 3,527 notes, 97 echoed grips and keyboard proposals matched the native controls exactly. The exercises above expose the bug. The stock presets check compatibility.

## Reproduction

Use a clean shell at the repository root. The keyboard-only transfer on [62548](http://127.0.0.1:62548/labs/continuonet/) has session prefix `965e11c2f4bc`. Adding the written bow clock gives `7594c904fcbf`. The [combined practice preview](http://127.0.0.1:63814/labs/continuonet/) is `6a1dc5aeab3f`. All use the independent R120 checkpoint `4f134d4cd3f6` and the installed recordings. The previous [61483 control](http://127.0.0.1:61483/labs/continuonet/) remains available. These local session identifiers include repository metadata.

~~~sh
.venv/bin/python -IB dev/practice/strain_windows.py
.venv/bin/python -IB dev/practice/strain_trial.py
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_ENTRANCE=2
export CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1 CONTINUONET_FIGURE=1
export CONTINUONET_INSIDE=1 CONTINUONET_SECOND=1 CONTINUONET_UNISSON=1
export CONTINUONET_HANDOFF=1 CONTINUONET_SUSTAIN=2 CONTINUONET_PLACEMENT=1
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -IB dev/practice/placement_panel.py
.venv/bin/python -IB dev/practice/placement_checks.py
export CONTINUONET_BOW_BARS=1
.venv/bin/python -IB dev/practice/bow_bar_mounted.py
.venv/bin/python -IB dev/practice/form_test.py --catalog --instrument viol
.venv/bin/python -IB dev/practice/bow_bar_presets.py 71102
.venv/bin/python -IB dev/practice/bow_bar_presets.py 71107
export CONTINUONET_STRAIN_PLACEMENT=1
.venv/bin/python -IB dev/practice/strain_mounted.py
.venv/bin/python -IB dev/practice/phase_withdrawal.py
.venv/bin/python -IB dev/practice/preview.py --port 0
~~~

The [grip capture](../../dev/practice/placement_browser.mjs) and [dance capture](../../dev/practice/strain_browser.mjs) document the separate Play runs on the control and trial ports. To recheck the recorded comparisons without opening a browser, run the commands below. The trials use the earlier table `03e429943b5d` and the dance policy `a2d7c6ed4435`. The new pretraining run remains outside both mounts.

~~~sh
node dev/practice/placement_browser.mjs 62548 965e11c2f4bc --compare
node dev/practice/strain_browser.mjs 63814 6a1dc5aeab3f --compare
~~~
