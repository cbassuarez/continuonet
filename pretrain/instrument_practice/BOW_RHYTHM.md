# What can one bow say over a long note?

## Before fitting

I want to keep the bass alive without giving it a new tune. On one course a finger can stop a third and come back without changing the bow stroke. On a double stop the bow can leave one course and touch it again. The second action contains an interruption and one fresh onset. I cannot treat it as two pitched attacks. A necessary reversal of a long bow is a third, separate event.

The [previous test](THIRD_TIMING.md) studied only the two notes at the end of a one-quarter return. This experiment includes the preceding written duration. A long first value, a pair of short notes and an even three-note group can occupy the same space. The player knows the meter, the placement of the bass attack, the intended length of the grip and the coming position of the bow. It cannot know how a musician would have interpreted the score. Preserve an unchanged reading when an offer cannot fit.

### Evidence and rivals

I screened note rows from the training concerts for support. Third-and-back triples in the lower parts were confined to even eighths in spans of 1.5 quarters in that preliminary screen. Broaden the inference question before opening the diagnostic data. Can the rhythmic placement of **any written departure and return** in the bottom part be predicted from other triples in the same role, given the window width? A win here would permit a trial across pitches. It cannot establish a historical rate for divisions by a third.

Use the pinned DCMLab Couperin concert archive and the [same split](PEDALS.md). Train on Concerts 5 through 10. Leave Concerts 1 through 4 alone. Diagnose Concerts 11 through 14 and Parnasse separately. They have been seen for other questions. Count exactly three successive different attacks in one voice, with one pitch per attack, excluding rests, grace groups, overlaps, ties, and bar crossings. Preserve the written pickup phase. Require exact widths of 1.5, 2, 3 or 4 quarters. Give each movement equal mass at a supported context. Use fixed smoothing of three movements, twelve windows and three titles across two collections for specialization. No tuning on the diagnostic concerts.

Compare width alone, meter, phase within meter and the previous alternatives with an extra return-specific adjustment. Pretrain on the upper parts and adapt to the lower staff. Compare with a fit on the lower staff alone and a shuffle of metrical phase within movement and width. Report title-balanced log loss first by concert, then averaged over represented concerts. For the timing trial use the simplest model within 0.005 nats of the best training-fold loss on lower returns. Measure both complete and nontrivial widths above 1.5. Retain the timing transfer only if it beats width alone outside training on average and in most represented collections and beats the phase shuffle on average if it uses phase. Otherwise preserve the previous timing and document the failure. Report counts of the specific third and return separately. Leave unsupported long widths and dotted pairs out of this transfer. The separate, broader [cell study](CELLS.md) addresses dotted gestures in other settings.

### In the instrument

Even if the fit fails, repair the simple bar-crossing rejection. Keep a complete pair in a single final measure, support it on a real stroke, preserve any written change, release or pause, and compare a rejected offer to its undivided gesture. A written hold is not an invitation to bow a solo over every bar. Distinguish zero, silent and bare choices, held obligations, and ordinary reversals from optional divisions. Check off, sparse, moderate, rich and florid. Report the number of unchanged pitches, onset differences, and heard changes through the actual Web Audio sampler and saved takes.

## What the fit could predict

[Training](fit_bow_rhythm.py) selected the upper-voice prior adapted to the lower staff with metrical phase. Its mean loss on the training folds was 0.42938 nats against 0.43999 for width alone. The [diagnostic results](bow_rhythm_fit.json) reversed that ordering. Lower numbers are better.

| Lower staff target | Examples | Movements | Phase | Width | Phase shuffle | Concerts won against width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All returns | 164 | 21 | 0.26521 | 0.25209 | 0.26585 | 3 of 5 |
| Longer than 1.5 quarters | 38 | 9 | 1.33588 | 1.12620 | 1.22714 | 3 of 5 |
| Out by a third and back | 7 | 5 | 0.05613 | 0.03350 | 0.06565 | 0 of 4 |

The training set had 3,769 windows including 449 lower returns. Its 43 third-and-back returns were all even eighths. The diagnostic set had 2,261 windows. We included all eligible rhythms while estimating competing alternatives, including triples ending in a 3 to 1 pair. Only three training and two diagnostic lower returns had that ending. No such rhythm was introduced into playback. The earlier hypothesis about a specific dotted pair remains open.

Concert 14 supplies just one longer return. Under equal concert weighting it has a fifth of the weight in that row. Omitting it would flip the comparison with width on both main measures. We kept it. The evidence is too thin to replace the player's even return with a learned timing choice. No fitted table enters the sampler or reader. This result concerns a specific three-note pattern. The broader [meter evidence](CELLS.md) still distinguishes equal written durations at different positions in the measure.

The archive is the DCMLab [Couperin concerts](https://doi.org/10.5281/zenodo.15027239), held locally for research. See [credits and terms](README.md#research-credits), including the notices for Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. We counted groups of successive written attacks. We used no listening reference or performer transcription as a timing label. The lowest written staff is a proxy for the bass part. It gives no bowings or evidence that a musician would ornament a particular note.

## What reached the hand

In the opt-in [string player](string_player.py), the original written duration and elapsed time still guide the offer. Only the last quarter of the host needs to fit in one bar. Its position wraps in score time at 960 ticks per quarter. A two-bar hold can now receive a return. A pair that itself straddles a barline remains outside this trial. A failed upper-string lift now restores the undivided bow from its incoming state. The harmony supporting a stopped third must actually overlap the time it sounds, ending before the finger seats for the return.

The [window test](../../dev/practice/bow_windows.py) isolates eligibility at every eighth-note position in 4/4, 6/8, 3/2 and 12/8. With the probability draw forced, 282 old choices stayed identical, 1,750 became eligible and 220 straddled a boundary. These are proposal tests. The following counts instead use the full reader and the actual bow. Both original exercises start on C, use seeds 96131 through 96146, and have 16 takes per column. The previous player issued zero optional divisions on these opening notes.

| Opening | Off | .25 | .5 | .75 | 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4/4, eight quarters at 60 | 0 | 6 | 8 | 7 | 12 |
| 6/8, six quarters at 64 | 0 | 6 | 8 | 8 | 11 |

At 1 the 4/4 group had ten thirds and two reentries. The 6/8 group had nine thirds and two reentries. A higher offer rate can still yield fewer successful gestures on a small set of seeds. Fingering, the proposal and available bow matter. The silent, bare, light and changing-figure controls stayed unchanged. The 164 paired requests kept their keyboard proposal, seed and opening shape. In nine readings the next double stop came 7.10 ms later because the previous finger had moved from an open string into first position. No later pitch, tag or release changed.

The [larger panel](../../dev/practice/viol_time_panel.md) uses different continuations and covers 5,245 slots. Its eight-quarter tests gave 13 divisions in 16 takes at each of 60 and 120. The shortest positive overlap with the supporting pitch class in this panel lasted only 19 ms. The [independent audit](../../dev/practice/bow_harmony_test.py) tested 17 full forms and 32 holds of eight and sixteen quarters. In that smaller set all 158 third excursions had at least 63 ms of support. Only the Rondeau changed among those forms. At event 51 the keyboard's supporting pitch had arrived 8.31 ms too late. The trial kept the original pitch there. No overlap test establishes audible harmonic support or human playability.

## Listen on the recorded bass viol

The [pickup test](../../dev/practice/viol_phase_test.py) carries a repeated French courante in 3/2 and a separate compound-meter exercise in 6/8 through a continuation. Both versions of the hand produced identical reports for all 252 positions, including which beat the proposed return begins on. Treating the beginning of the performance as the downbeat would give the wrong phase for all 172 eligible hosts.

The [4/4 exercise](http://127.0.0.1:8859/labs/continuonet/?seed=96131#k=C&m=4%2F4&n=1&s=96131&b=C3%3A53*8+%7C+G2%3A7*2+C3*2&i=viol&q=60&g=air&r=italian&e=1&c=italian&t=micro) changes from C to E at 6.801 seconds and returns at 7.286. The [6/8 exercise](http://127.0.0.1:8859/labs/continuonet/?seed=96136#k=C&m=6%2F8&n=1&s=96136&b=C3%3A53*6+%7C+G2%3A7*1.5+C3*1.5&i=viol&q=64&g=air&r=italian&e=1&c=italian&t=micro) briefly leaves the upper E while keeping the C underneath. The E rejoins at 4.853 seconds. Both gestures come late. The earlier bow change still sounds like a fresh bow. These exercises address the end of the note only.

The [browser test](../../dev/practice/bow_length.mjs) checked Play, reopened saved takes and matched the selected FLACs and contact times at the take format's 5 ms resolution. The stereo renders use those fresh schedules through the recorded Web Audio viol and room. The [4/4 pair](../../local/instrument_practice/bow_length/whole-pair.wav) has its trial at 15.48 seconds, the [6/8 pair](../../local/instrument_practice/bow_length/compound-pair.wav) at 11.34. Each begins with the earlier reading. The first stereo differences at 6.740 and 4.364 seconds precede the new contacts because the old sounds release into them. The two examples kept every later contact identical.

## Reproduce

Use the same sealed R120 reader and [recordings](viol_bank.md) in both previews. The original 8858 mount was be26c5cd5bc9, the identical-sounding flag-off rebuild 2a408c786e13 and the new 8859 study 51faa8dc553e. The session fingerprint includes checkout metadata. For rebuilt previews use the two fresh checkpoint identifiers with the browser test's `--pins CONTROL TRIAL` option.

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/fit_bow_rhythm.py
.venv/bin/python -B pretrain/instrument_practice/viol_gesture_test.py
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2
for arm in 0 1
do
    export CONTINUONET_BOW_RHYTHM=$arm
    .venv/bin/python -IB dev/practice/bow_windows.py
    .venv/bin/python -IB dev/practice/bow_harmony_test.py
    .venv/bin/python -IB dev/practice/viol_time_panel.py
done
.venv/bin/python -IB dev/practice/viol_time_panel.py --compare
.venv/bin/python -IB dev/practice/viol_phase_test.py
.venv/bin/python -IB dev/practice/strings_test.py
# Serve these two mounts in separate terminals with the same exports.
CONTINUONET_BOW_RHYTHM=0 .venv/bin/python -IB dev/practice/preview.py --port 8858
CONTINUONET_BOW_RHYTHM=1 .venv/bin/python -IB dev/practice/preview.py --port 8859
node dev/practice/bow_length.mjs
~~~
