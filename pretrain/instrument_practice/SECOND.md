# When to take the second string

## Decision before fitting

I want the viol to spend an occasional double stop where the player can get into it, let it sound and reach the next bass without rushing the attack. I want to compare two places in the same passage with one double between them. I also want to hear the difference between an established upper string ringing and the bow explicitly going back to that string after its support has gone.

The [last trial](INSIDE.md) gave a bow a new way to recontact the second course. The current random offer precedes the choice of hand. It can select a grip that leaves the next attack too little time. It can also renew a departing upper note simply because it occurred earlier. [The preflight](../../local/instrument_practice/second/catalog_diag/README.md) checked the actual upper contacts in the 39 mounted scores and 17 additional forms. All their double stops fit the figures. Twelve upper returns, all from the earlier final division, had no corresponding pitch class left anywhere during that contact. Proposal overlap is evidence for an optional attack. An early key release alone does not cancel the written harmony.

The frequency of double stops, their allocation within a phrase and the choice of which pitch to reinforce are different questions. The concert archive used in the previous study offers only five two-note attacks on the lowest staff in Concerts 5–10 that have a playable two-course mapping here. Those are not labeled viol accompaniments. Keep the existing count and pitch chooser. Test allocation with mechanical supervision. Leave open-string unisons at cadences as a separate task. Keep the unison control unchanged.

## Fixed comparison

Freeze R120 4f134d4cd3f6 and practice 9af505def9f2. Preserve the sampler, amount and source proposal. Train only on independently enumerated hand contexts, with no pieces, saved takes, listening material, reported five Ds or other sessions’ families. For each center, compare an adjacent double with its bass alone at the same fret. Simulate the same previous and next single notes with the finite bow. Measure extra delay at the host and next attack relative to their respective spans, plus 0.2 times the extra delay in seconds. These are model costs. They exclude discomfort, resonance and a player's musical judgment.

Split by the signed incoming and outgoing intervals before choosing register, tempo, shape or articulation. Generate 5000 training and 1600 held pairs with seed 739201. Discard exact ties for fitting. Fit a pairwise logistic ranking, 20 Newton iterations, ridge .002. Compare the full model to one without the next hand, the longer available time, the existing hand utility and shuffled targets. Require lower held mean delay regret than every control and better than chance agreement. Retain failures. Never use the numerical result as permission to change a written pitch. Apply only in a separate practice snapshot. Test equal counts within each reading on the reused catalogue, fresh forms and an independent exercise. Check refusals, echo, masks, suspensions, off, continuations, earlier interior divisions and exit grips. Use the first changed catalogue passage from a documented early print or original exercise for Play and replay. Keep the earlier Strozzi opening as an independent check of the final lift.

Regard support for an upper attack and reaching a very short next bass as separate checks even if the fit fails. A hard simultaneous keyboard attack test would reject many rolled openings. Keep staggered attacks with real overlap and check actual time after the hand has moved. Allow another string pair on a refused physical transition only if it keeps the pitches and makes the next hand possible. Use the same reader and project the selected hand before committing to the player.

## Listening result

[Strozzi, Lagrime mie](../../local/instrument_practice/second/listen/8851/strozzi-pair.wav) plays the opening twice, with the revised reading at 7.60 seconds. The open E continues under B on the second course, second fret. B comes back at 2.382 seconds into both readings. At 4.083 it leaves again. The earlier player brought it back at 4.764, despite the proposed keyboard B ending at 4.073. Now the bow stays with E. The complete take loses two late B contacts, with every other scheduled contact unchanged. This is the [practice reduction from the 1659 print](../../dev/practice/SOURCES.md).

[The original Loure exercise](../../local/instrument_practice/second/listen/8851/loure-pair.wav) plays part of the second A in each reading, with the trial at 8.10 seconds. Listen around 2.56 and 5.01 seconds into each excerpt. The extra string moves from C3 above A2 to D3 above B2. The lower layer tags change on A and B, though both use the same respective sample as before. The intervening D3 arrives 12.23 ms earlier. Both readings retain all 103 contacts. The chord locations are audible. The decision could also be obtained with a simpler rule.

Both clips use the [recorded Kristina Wolfe bank](viol_bank.md) and the same player, room and gain, with a 120 ms taper at the end of each excerpt and 600 ms of silence between them. [Browser receipts](../../local/instrument_practice/second/listen/8851/report.json) verify Play, the exact selected samples, and replay to the saved format's 5 ms resolution. After the first live calls the test accelerated the transport clock and rendered the complete issued schedules through Web Audio. The recorded sound uses the model's bow plane and timing with individual recorded notes. It cannot capture the interaction between two strings on the same real bow.

[Play Strozzi on 8851](http://127.0.0.1:8851/labs/continuonet/?seed=71102#k=Em&m=4%2F4&n=1&s=71102&b=E3*4+%7C+E3*4+%7C+E3*2+F%233%3A6*2+%7C+E3*2+D3%3A6*1+E3*1+%7C+D3%3A6*2+C3%3A7*2+%7C+C3%3A7-6*4+%7C+B2%3A%23*4+%7C+B2%3A6*1+A2*1+G2*2+%7C+G2*2+G3*2&i=viol&q=48&g=air&r=italian&e=0.75&c=italian&t=micro)

[Play Loure on 8851](http://127.0.0.1:8851/labs/continuonet/?seed=71128#k=G&m=6%2F4&n=1&s=71128&b=G2%2A1.5+A2%3A6%2A0.5+B2%3A6%2A1+C3%2A2+A2%3A6%2A1+%7C+D3%2A1.5+C3%3A42%2A0.5+B2%3A6%2A1+C3%2A1+D3%3A4-3%2A2+%7C+G3%2A2+F%233%3A6%2A1+E3%2A2+C%233%3A65%2A1+%7C+D3%2A2+G2%2A1+D2%2A3+%7C+G2%2A1.5+A2%3A6%2A0.5+B2%3A6%2A1+C3%2A2+A2%3A6%2A1+%7C+D3%2A1.5+C3%3A42%2A0.5+B2%3A6%2A1+C3%2A1+D3%3A4-3%2A2+%7C+G3%2A2+F%233%3A6%2A1+E3%2A2+C%233%3A65%2A1+%7C+D3%2A2+G2%2A1+D2%2A3+%7C+D3%2A1.5+E3%2A0.5+F%233%3A6%2A1+G3%2A2+B2%3A6%2A1+%7C+C3%2A1.5+B2%3A6%2A0.5+A2%2A1+D3%2A2+D2%2A1+%7C+G2%2A2+B2%3A6%2A1+C3%2A1.5+B2%3A6%2A0.5+A2%2A1+%7C+D3%3A4-3%2A3+G2%2A3+%7C+D3%2A1.5+E3%2A0.5+F%233%3A6%2A1+G3%2A2+B2%3A6%2A1+%7C+C3%2A1.5+B2%3A6%2A0.5+A2%2A1+D3%2A2+D2%2A1+%7C+G2%2A2+B2%3A6%2A1+C3%2A1.5+B2%3A6%2A0.5+A2%2A1+%7C+D3%3A4-3%2A3+G2%2A3&g=loure&r=french&i=viol&q=75&e=1)

## Three separate changes

1. **Support at the instant of playing.** [Check the actual contacts](second_course.py) after delays, damping and lifts. Count a single overlap of at least 30 ms with a proposed key of the same pitch class. A late rolled chord can qualify. If the final re-entry lacks support, the [bow](viol_gesture.py) leaves at the intended lift, retains the stopping hand and finishes on the bass alone. It carries this new bow plane across a cut. If the whole optional upper note lacks support, replay that grip from the incoming hand on one course. The 30 ms cutoff is an editorial choice. An earlier attempt to leave the upper string sounding uninterrupted added 4.91 seconds of uncovered sustain. That version is [preserved as a control](../../local/instrument_practice/second/panel/trial-bc88fd967829-e85db27418/report.json).
2. **An otherwise refused attack.** The [fingering guard](second_guard.py) previews a known very short following single with its actual hand and allocated time. It tries another adjacent pair only after a refusal. The sounding MIDI pair and following grip must match. Changing courses can still change intonation and timbre. This rescue excludes forms, intervening cuts, compound figure changes and hand masks on the following event. An impossible new crossing can fall back to the original projection on the same keyboard proposal.
3. **Which moment gets the second string.** The [fitted model](second_rank.py) scores the extra effort at each eligible position. Compare neighboring opportunities with the same simple figure, stable proposal coverage of at least 75%, identical lower stops, no existing division or echo and single-note neighbors. Try at most one exchange in the whole reading. Check the candidate in a private hand against the exact cost in the full player before accepting. Require the same surrounding grips, bow directions, original slurs, echoes, earlier releases and ornament gestures. A later attack may be delayed by at most 8 ms. Preserve the whole outgoing state at a signed continuation. The keyboard reader runs once.

### Mechanical learning and transfer

[Fit](fit_second.py) and [aggregate results](second_fit.json). Among 361 signed interval pairs, 72 were reserved before choosing shapes and durations. The training and held sets had 3,765 and 1,171 non-tied comparisons. Scores below are on the held comparisons. Regret is the mean excess normalized delay cost of the selected location. Lower is better. Prediction ties receive half credit.

| Decision | Correct | Regret |
| --- | ---: | ---: |
| With next hand | 67.68% | .00498 |
| Current hand only | 61.02% | .01154 |
| Existing hand utility | 53.93% | .01367 |
| Longer note | 52.48% | .01745 |
| Shuffled training decisions | 48.80% | .02454 |
| Equal chance | 50.00% | .01850 |

[Transfer check](../../dev/practice/second_motion.py) on [four original 16-note exercises and 20 seeds per exercise](../../local/instrument_practice/second/motion-9e694d52ba34.json). All used the same 80 reader proposals, total double counts and a ceiling of one proposed exchange per reading. Each choice had the same subsequent physical checks. The following numbers are sums across all 80. The checks can themselves select for lower delay. The 6/8 exercise changed zero times for every method.

| Choice | Exchanges proposed | Accepted | Reduction in normalized cost | Total reduction in attack delay |
| --- | ---: | ---: | ---: | ---: |
| Next hand | 15 | 7 | .0963 | 85.4 ms |
| Current hand only | 16 | 8 | .1161 | 99.7 ms |
| Longer note | 20 | 7 | .0630 | 54.7 ms |
| Random order | 15 | 6 | .0658 | 57.2 ms |

**Hold the placement model for research.** It passed the simulated test. The simpler model did better in the complete exercises. In 56 catalogue readings the full, current-only and random orders all produced the same single successful exchange in the Loure. There is no listening preference evidence here. The release and hand checks run independently with `CONTINUONET_SECOND=guard`. The trial on 8851 includes the full experiment.

### Physical and player checks

* [Same-pitch guard](../../dev/practice/second_guard_test.py) kept all 10,016 prior successes across 10,368 deliberately difficult transitions. Of 352 refused transitions, 66 were recoverable with the same pitches, 286 remained refused. A3–E4 moved from courses 2 and 1 to 3 and 2. In the [fixed-clock projection](../../local/instrument_practice/second/check-7363c436671d.json) this left 16.71 ms for the following F♯2. This is a feasibility limit, too short to establish a convincing musical note.
* [230 paired projections](../../local/instrument_practice/second/panel/trial-9e694d52ba34-ad8df6434b/report.json) cover 3,537 grips, 525 double stops, 108 echoes and 23 earlier interior returns. All 14 upper contacts without a simultaneous matching pitch class, and one with 22.8 ms of overlap, were final returns. They are gone. Forty-one doubles still have matching keyboard support for less than half their upper-string duration. Keyboard overlap is an imperfect accompaniment proxy.
* The [guard alone](../../local/instrument_practice/second/check-7363c436671d.json) changed 13 readings. [With placement](../../local/instrument_practice/second/check-9e694d52ba34.json), 14 changed. Both retained every double count, lower pitch and course, earlier interior return and bow direction. In the full trial six lower contact schedules changed, including one crossing into the Menuet repeat. All exit grips and final physical bow states matched. The Loure retains the new placements in its repeat history. The five archived harpsichord pedal settings, disabled, light, silent and hand-mask controls stayed unchanged.
* [Upper exits](../../dev/practice/second_exit_test.py) cover 64 forced exits and 960 ensuing movement and rest combinations. [Seven continuation chains](../../local/instrument_practice/second/stream/3f9108cf2e21-9e694d52ba34-774903c936/report.json) had 21 paired stages with six upper releases, including cuts after a silent bass. Four signed states carried a bass-only bow exit. Following crossings grew from 24 to 32 ms and 32 to 40 ms. All bass contacts and keyboard states in these chains matched. The 28 repeated calls with incoming state were deterministic.
* Historical roles differ. [Peter Walls on Jones, pages 69–71](https://vdgs.org.uk/chelys/05chelys1973-4.pdf#page=65) discusses a plain bass and a chordal lyra-viol accompaniment, including a count of 49 chords and 32 singles for one song. Its tuning and role prevent transferring that proportion to a six-string continuo part. [Rousseau, 1687, pages 102–103](https://static1.squarespace.com/static/6390a1a4a8fe0f4b2d688f5c/t/6616794491288f4a911769ca/1712748880599/Rousseau%2BTraite%2Bde%2Bla%2Bviole.pdf) discusses open and stopped unison reinforcement at suitable cadences. That leaves a separate test of the same pitch on two courses, without inferring another interval.

## Reproduce

Use the [practice setup](../../dev/practice/README.md). The archive under local/instrument_practice/inside needs the prior [INSIDE](INSIDE.md) control and trial receipts. Keep that snapshot on 8852. The [browser requests](../../local/instrument_practice/second/listen/requests.json) specify the full addresses and windows. The browser script writes fresh directories only.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1
export CONTINUONET_ENTRANCE=2 CONTINUONET_FIGURE=1 CONTINUONET_INSIDE=1
.venv/bin/python -IB pretrain/instrument_practice/fit_second.py
.venv/bin/python -IB dev/practice/second_guard_test.py
.venv/bin/python -IB dev/practice/second_exit_test.py
.venv/bin/python -IB dev/practice/second_panel.py --baseline
.venv/bin/python -IB dev/practice/second_panel.py
.venv/bin/python -IB dev/practice/second_motion.py
.venv/bin/python -IB dev/practice/second_stream.py
.venv/bin/python -IB dev/practice/second_verify.py guard
.venv/bin/python -IB dev/practice/second_verify.py 1
CONTINUONET_SECOND=1 .venv/bin/python -IB dev/practice/preview.py --port 8851
~~~

With the two servers running, pass their actual pins.

~~~sh
node dev/practice/second_browser.mjs 8852
node dev/practice/second_browser.mjs 8851 9e694d52ba34
~~~
