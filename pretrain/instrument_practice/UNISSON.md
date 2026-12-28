# Two strings on one final note

## Question before the trial

I want the bottom of a French cadence to gather weight while keeping its pitch and its place in the measure. I should hear the difference between reinforcing the same note with two real courses and turning up the open string. I also want an ordinary single note when the left hand would have to hurry or when support for the harmony is still changing.

[Jean Rousseau, Traité de la viole, Paris 1687, printed pages 102–103](https://upload.wikimedia.org/wikipedia/commons/8/84/Trait%C3%A9_de_la_viole_%28IA_imslp-de-la-viole-rousseau-jean%29.pdf#page=121) recommends the doubled unison in accompaniment, especially at final cadences on an open string, subject to time and ease of the hand. Neither its incidence in a modern catalogue nor its desirability in every recording follows from that recommendation. The study uses the French school setting, all positive levels, the last bass arrival in a closed reading, a dominant with a leading third, a simple unmarked home tonic, two written quarters and at least one second. Keep written suspensions, echo, light and hand instructions intact. Leave the existing octave request alone. Do not touch an open continuation or change an intermediate strain ending.

Compare the same R120 offer and the same keyboard clock with and without the new grip. Use the 8851 practice control 9e694d52ba34 and a new opt-in snapshot. Reject any substitution of an already occupied double stop or unsupported sample. Allow at most 12 ms of extra preparation, no more than 40 ms absolute delay and at least 200 ms playing together on each stroke. Only time verified free on the preceding open course may pay for a position change. Seat a new stop after release. Check the actual subsequent transfer from the retained hand separately.

Use the first qualifying D4 among the two complete-bar D-major exercises and the shorter ending, seed 72241 at 72 BPM. Also check the first qualifying French dance at the catalogue seed and a longer closing bow with a reversal. Keep the original attack and decay in the player. Compare each pair at actual gain and again with gain matched on the simultaneous contacts. At a shared pitch two recordings may reinforce or partially cancel. Use the measured dry signal at .75, 1.5 and 3 seconds to select between the ordinary dynamic and one quieter for the two strings. Aim for about 1 dB above the open string, with no upward layer substitution, under 4 dB extra body level and no clipping. Reserve 1, 2.25 and 3.75 seconds to check the decision. Measure the actual player separately. Preserve every earlier contact, bass time and all unrelated takes. No listening examples supply fitted labels.

## Listen to the final note

[Play the D-major exercise](http://127.0.0.1:8850/labs/continuonet/?seed=72241#k=D&m=4%2F4&n=1&s=72241&b=D3%2A2+G3%2A2+%7C+A3%3A4-3%2A4+%7C+D4%2A4&i=viol&g=air&r=french&q=72&c=key&t=micro&e=0.75) or [play the earlier hand](http://127.0.0.1:8851/labs/continuonet/?seed=72241#k=D&m=4%2F4&n=1&s=72241&b=D3%2A2+G3%2A2+%7C+A3%3A4-3%2A4+%7C+D4%2A4&i=viol&g=air&r=french&q=72&c=key&t=micro&e=0.75). The final D4 enters at 6.74 seconds. Listen for the second string joining the sound as it settles and for the second stroke after the bow turns. All comparisons below start with the open string alone at the cadence. Each matched file trims the approach and attenuates the louder ending to match stereo RMS while the courses sound together.

| Reading | With the approach, second take starts | Matched ending, second take starts | Change through room and compressor |
| --- | --- | --- | ---: |
| D4 in D major | [9.10 s](../../local/instrument_practice/unisson/listen-written/8850/treble-pair.wav) | [5.86 s](../../local/instrument_practice/unisson/listen-written/8850/treble-matched.wav) | +0.75 dB |
| Canarie, G2 on the final B | [8.80 s](../../local/instrument_practice/unisson/listen-written/8850/canarie-pair.wav) | [3.02 s](../../local/instrument_practice/unisson/listen-written/8850/canarie-matched.wav) | +1.23 dB |
| Loure, G2 on the final B | [8.80 s](../../local/instrument_practice/unisson/listen-written/8850/loure-pair.wav) | [4.39 s](../../local/instrument_practice/unisson/listen-written/8850/loure-matched.wav) | +0.84 dB |

I hear the color change more clearly in the sustained D4. Canarie is subtle once levels match. Loure includes a 7.13 ms later entry and a 72.16 ms earlier reversal. Its difference includes bow timing. Both B strains were written for this project. The [browser report](../../local/instrument_practice/unisson/listen-written/8850/report.json) confirms AABB for both. An earlier test link used the player's expanded sharp-third spelling and lost recognition of Canarie. The [request builder](../../dev/practice/unisson_requests.mjs) preserves the exact preset on the staff.

The [bank](viol_bank.md) uses individual recordings by Kristina Wolfe, [Orchidea](https://www.orch-idea.org/datasets/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), trimmed, looped, tuned and mixed here. Only D4 has an explicitly labelled open recording in the pairs. The open positions for G2, E3 and A3 are inferred from the named course and measured pitch. The explicitly open G recording clips. C3 has no verified pair. The simulation combines two separately recorded bows. Coupling between vibrating strings, changes in how the hair loads each string, and the player's tiny pitch corrections remain unmeasured.

## What the hand can do

* [Settle earlier choices](second_course.py) on the original keyboard proposal. When the last position is a single open string, replay only the chosen allocation with a clean hand before commitment. The same reader runs once. The [offer](unisson.py) requires at least 30 ms of continuous overlap between the keyboard proposal's leading third and an actual dominant contact on the viol. The viol alone is audible in these examples. The leading third is harmonic evidence in the proposal.
* [Charge the hand](viol_gesture.py) for shifting, pressing, changing the bow plane and turning the bow. Credit only the last uninterrupted open stroke against the shift. In the [entry test](../../dev/practice/unisson_entry_test.py), preparation over A3 reduced D4 delay from 43.39 to 16 ms. Both strings follow one finite bow path. The stopped note damps earlier. Refuse proposals that add a stroke, reverse its direction or miss the entry or contact bounds.
* [Transfer tests](../../dev/practice/unisson_hands_test.py) exercise five possible unisons against 237 neighboring grips, both directions and six durations. Some short transfers fail by design. The [full reader](../../local/instrument_practice/unisson/reader-150e45ecdf36.json) doubled 11 of 24 targeted readings. D4 worked at all four positive amounts. Off, solo, octave, light, silence, an explicit 5/3, a soft layer without matching recordings, a wrong hash and an open continuation retained the control. The return closed with a double. All five earlier keyboard schedules, pitches and clocks remained exact.
* In the [230 cached offers](../../local/instrument_practice/unisson/panel/README.md), eight final G2 arrivals changed. All 4,823 preceding contacts, 112 internal strain endings and 525 existing double stops survived. The maximum entry delay was 23.13 ms. Armide's appended close used mf for an f request and reversed 85 ms earlier. None of the catalogue endings reached D4. The D-major exercise checks the explicit open recording separately.

## Full forms and replay

At seed 71102 the mounted reader scheduled and reloaded 17 complete forms on [viol](../../local/instrument_practice/unisson/forms-46c02730bdfe-viol.log), [harpsichord](../../local/instrument_practice/unisson/forms-46c02730bdfe-harpsichord.log) and [organ](../../local/instrument_practice/unisson/forms-46c02730bdfe-organ.log). Each passed through 69 sections with 34 returns. The three A visits in the harpsichord rondeau yielded 35, 37 and 48 contacts, with distinct pitch sequences. The [catalogue check](../../dev/practice/written_catalog.py) recovered 39 credits after reopening written addresses, including 7 links to comparison models, 16 AABB and one ABACA. It checked the destination stored with the score and removal on editing. It did not check remote availability. These are local scheduling and encoding checks. The three audio comparisons above also exercised live Play and saved replay in headless Chrome.

## How much of each string

The [stroke timing check](../../dev/practice/unisson_speech.py) swept 27,440 constructed approaches in G, E, A and D, changing the incoming position and span, accent, articulation and final duration. Of these, 21,686 were accepted. Across their 30,899 strokes, the shortest projected joint contact was 745 ms. Using the recorded settling markers and actual playback rates, then reserving 55 ms for the release splice and 5 ms for saved timing, the [smallest projected settled interval](../../local/instrument_practice/unisson/physics/speech.json) was 399 ms on E3. D4 had at least 539 ms in this grid. These are timing margins. They do not measure whether one string masks the other.

The first idea of changing only the sample layer failed. The nominally quieter G2 could make the attack louder. The first constant-gain search also missed the 4 dB maximum for G2 mf with a stopped gain floor of 0.40. I lowered that floor to 0.20 and required compliance before ranking. Both sets of durations had already been inspected. Treat the second set as a diagnostic of the revised method.

[The fit](fit_unisson.py) uses the measured dry power of the individual contacts and their sum to retain the interference term. For each pitch and actual layer it searches open gains 0.65–1 and stopped gains 0.20–1 in steps of 0.005. Target +1 dB against the open course, weighting the body 1 and the first 120 ms 0.4, with an additional 0.1 times the squared gain difference. This is an engineering target. An unavailable layer can move down one step. The level target uses that selected layer, so it may fall short of the original forte. The [sampler](../../dev/practice/unisson_balance.js) matches the time, direction, layer, open and stopped courses, two file hashes and output bus. No global volume adjustment was made.

| Dry body, 36 exact pairs in each set | Raw RMS error, dB | Both at equal power, dB | Fitted RMS error, dB | Highest fitted change, dB |
| --- | ---: | ---: | ---: | ---: |
| [0.75, 1.5, 3 seconds](../../local/instrument_practice/unisson/levels-8850/150e45ecdf36/calibration.json) | 3.64 | 2.35 | 0.84 | 2.71 |
| [1, 2.25, 3.75 seconds](../../local/instrument_practice/unisson/levels-8850/150e45ecdf36/held.json) | 3.61 | 2.12 | 0.83 | 2.63 |

The largest raw change was +8.92 dB. The fitted peak sample magnitude stayed below 0.441. G2 mf still loses about 1.25 dB in its first 120 ms, and soft A3 can partly cancel. Both scheduling orders produced identical audio. Solo and unsupported layers had zero measured drift. Browser Play and restored takes selected the same files and bow tags at the existing 5 ms saved resolution. The mix belongs to the checkpoint. The take contains no gains or audio.

## Reproduce locally

The [control](http://127.0.0.1:8851/labs/continuonet/) is `9e694d52ba34`. The [listening build](http://127.0.0.1:8850/labs/continuonet/) is `150e45ecdf36` on R120 `4f134d4cd3f6`. A subsequent direct helper check declines a prior double when the caller omits individual contact times. The native path always supplies them. Rebuilding with this check gives `46c02730bdfe`. [All 230 case records](../../local/instrument_practice/unisson/panel/trial-46c02730bdfe-d3a15f0267/report.json) and [all 29 reader records](../../local/instrument_practice/unisson/reader-46c02730bdfe.json) match the listening build. Its [original source files](../../local/instrument_practice/unisson/snapshot-150e45ecdf36/) remain local.

~~~sh
.venv/bin/python -IB dev/practice/unisson_entry_test.py
.venv/bin/python -IB dev/practice/unisson_hands_test.py
.venv/bin/python -IB dev/practice/unisson_speech.py
node dev/practice/unisson_balance_test.mjs
.venv/bin/python -IB dev/practice/unisson_panel.py
.venv/bin/python -IB dev/practice/unisson_verify.py
node dev/practice/unisson_requests.mjs
~~~

For a fresh server when 8850 is free, use the [practice setup](../../dev/practice/README.md) with these flags.

~~~sh
CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_ENTRANCE=2 \
CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1 CONTINUONET_FIGURE=1 \
CONTINUONET_INSIDE=1 CONTINUONET_SECOND=1 CONTINUONET_UNISSON=1 \
.venv/bin/python -IB dev/practice/preview.py --port 8850
~~~

[Dry measurements](../../dev/practice/unisson_levels.mjs) use the original 8851 control and write once per pin. The [browser check](../../dev/practice/unisson_browser.mjs) uses a new directory from `node dev/practice/unisson_requests.mjs listen-new`. Set `UNISSON_LISTEN=listen-new` for both calls. Run the 8851 control first and supply the current session digest as the second argument after 8850 on the trial call.
