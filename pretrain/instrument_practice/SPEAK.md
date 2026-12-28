# Keep the harmony speaking

I heard my earlier trial use the room above the bass for a solo. Seb heard the same problem throughout the control range. I want each new attack above a held bass to bring part of the sounding chord back into focus. Let the third hang, pass the weight through another finger, change the pace of the broken chord, or touch two notes together. I should hear a change of harmony where the bass or its figures call for one. A stationary bass can still have an unfolding harmonic plan. The moving finger need not be a new top line.

Test the exact old address and changing long notes at sparse, moderate, rich and florid. Keep zero as the unornamented control. Count interior attacks from the chosen grip, pitch excursions outside it and single-note step runs separately. Check direct sound gaps with the measured sample profiles and compare the actual room render. Keep written bass attacks, prepared dissonances, required resolutions, hand feasibility, silent and bare positions. The organ sustains, so compare how it carries a grip without the extra harpsichord plucks. The viol still has its own hand and bow. Keep the earlier trials for comparison.

## Listening trial

The [practice player](http://127.0.0.1:8858/labs/continuonet/) serves a frozen R120 reader. Use the five D example below to compare the earlier reading with this one. The current Leonarda in the preset menu has a different bass. It already contains written changes over a longer pedal.

* [Five D attacks in the editor](http://127.0.0.1:8858/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71111&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian&e=0.5&c=italian&t=micro)
* [Moderate, before and after](../../local/instrument_practice/4e0e18fa808d/pair-pedal-50.wav). The new opening starts at 23.75 seconds. [Florid, before and after](../../local/instrument_practice/4e0e18fa808d/pair-pedal-100.wav) changes at 23.64 seconds. Both use the same 71111 performance seed and the same sampler. Only the louder take in each pair was turned down for comparison.
* [Archived D](../../local/instrument_practice/4e0e18fa808d/four-settings-pedal.wav), [Leonarda](../../local/instrument_practice/4e0e18fa808d/four-settings-leonarda.wav) and [Strozzi](../../local/instrument_practice/4e0e18fa808d/four-settings-strozzi.wav) each start with sparse, then moderate, rich and florid. Each cut lasts for two bass notes at the original volume. The last 90 ms fade into a short pause.

### What moves

[The pedal model](PEDALS.md) proposes a way out of the initial harmony and back. At 71111, the five Ds begin on a plain minor triad. The next bar has a fourth resolving to a third. A ninth resolves to the octave in the third bar. The fourth bar holds a six-four. The fifth returns to the opening grip. The register and the pitches of these grips are identical across the four settings in this example.

[The keyboard proposal](speaking.py) reserves a long position at the start of the hand's decision. Choosing at the end of the earlier passage planner alone still let a melodic strand in. Only after the grip, obligations and earlier contacts are known can a finger offer a new attack. Its age is measured from the actual onset across bass changes. The lifetime table is the measured one from R116 as mounted by R117. Written meter supplies available subdivisions. Elapsed time and the sound left on the keys affect which of them to use. A second key can arrive at once or roll in afterward. The other fingers have to support each lift. An organ holds its tone without this harpsichord treatment. The bowed instrument has a separate physical projection.

The candidate goes through the existing keybed trial, the hand solver, ordinary commitment and reader feedback. The complete performance still has to pass fingering and score checks. A failed trial restores any prospective releases. The optional reconsideration of a long note three positions before a newly voiced medial cadence fixes a specific failure. The earlier octave landing could strip a feasible long gesture and leave more than seven seconds of depleted treble. The old solver sets remain intact and the replacement has to pass the entire hand again.

[The preset adjustment](written_pedal.py) is local to the practice pedal planner. Its earlier quiet request covered all ten positions of Leonarda's opening. This put the same limit on all four intensity settings. For the harpsichord it now leaves the long unfigured positions free, retaining the request on the written changes and shorter positions. A return already within the grip can dispense with the previous automatic 88 ms release at the barline. The same rule applies to the feasibility trial and the played keybed. Explicit user masks bypass the proposal altogether.

[An independent fit](retouch_fit.md) compared which pitch to renew using ACoRD takes. The conditional pitch ranking lost to uniform choice on both reserved works. Its weights stay out of the player. The current choice and spacing preferences are hand-written. The earlier pedal harmonies use the fitted previous-family probabilities. No listener recording contributed targets or training examples.

### What reached the player

| Window, seed 71111 | Sparse | Moderate | Rich | Florid |
| --- | ---: | ---: | ---: | ---: |
| Archived five Ds, earlier upper attacks | 11 | 49 | 69 | 84 |
| Same opening, new upper attacks | 20 | 24 | 28 | 40 |
| Of those, returns supported by another finger | 9 | 13 | 17 | 29 |
| Current Leonarda, D through the middle of bar seven | 32 | 35 | 44 | 47 |
| Current Strozzi, opening E | 15 | 15 | 16 | 24 |
| Isolated F, eight written quarters | 5 | 9 | 12 | 17 |

The [hand audit](../../dev/practice/speaking_test.py) compares the ordinary R120 practice bridge to the new one. Across three seeds and the four positive levels, all 24 D and isolated F windows contained renewals supported by another finger. Off-grip attacks fell from 394 to zero. The step detector found 64 runs involving an outside key before and none afterward. All six off controls gave identical MIDI. The trials checked 2,256 committed contacts across all 30 complete readings. The two F voicings that changed were at 71107 on sparse and rich. Left hand attacks in the measured windows stayed fixed. Later incidental octave timings and key lengths could change. One single comparison at moderate or florid does not establish a stylistic norm.

The [current preset audit](../../dev/practice/preset_speaking.py) covers 32 other paired readings, including three new seeds. Every grip and bass attack agreed with its reference. The estimated time with no upper key above its measured lifetime threshold fell from an average 3.55 to 0.24 seconds per Leonarda opening. That estimate excludes the bass, room and sample tails. Each seed had four distinct attack sequences in Leonarda. Sparse and moderate Strozzi coincided at 71111. The other three seeds distinguished all settings. At florid in Strozzi the estimated gap total across four takes increased from 0.85 to 1.28 seconds. That time was at actual openings and releases, with no depleted key held in its place.

### Checks that still matter

The [clock panel](../../dev/practice/time_panel.py) keeps the isolated F and surrounding obligations consistent. At four written quarters and 60 BPM, the four seeds now give 5, 8, 9 and 6 upper attacks. At 30 BPM the counts rise to 12, 16, 16 and 11. At eight written quarters and 60 BPM they give 13, 17, 15 and 10. The longer nominal value alone has no consistent advantage at a matched duration. Fifteen of sixteen exploratory tempo pairs matched actual time within 2%. A shorter one-quarter or quick dance gesture can still include a scale.

The [harmonic comparison](../../dev/practice/harmonic_ablation.py) holds the accompanying register rule and keyboard proposal constant. Only the option to change harmony over the repeated D is removed. All 48 pairs have identical left-hand attacks and zero upper excursions. Among six consecutive individual attacks beginning with three different keys, count exact repetitions of those three pitches in the same order. A simultaneous chord interrupts the pattern. Sequential rolls count as separate attacks if at least 1 ms apart. These are overlapping opportunities within twelve takes at each level.

| Exact three-key cycles | Sparse | Moderate | Rich | Florid |
| --- | ---: | ---: | ---: | ---: |
| Single grip | 9/58 | 11/56 | 27/109 | 23/107 |
| Moving harmony | 1/112 | 2/112 | 14/131 | 26/160 |

The lingering risk is a repeating arpeggio at florid. The harmonic route helps most at the lower settings. The [42 paired controls](../../dev/practice/speaking_controls.py) also cover different bass notes, single long dominants, meters, keys, masks, zero and both keyboard instruments. Four joined passes preserved all 438 physical contacts and the history chain. The middle two fixed-seed passes still coincide here. The other session is working on the shared return logic. The separate [suspension pilot](../../dev/practice/resolution.md) stays outside this trial because later cadence timing changed. The current player can still leave a long gap over a prepared fourth.

### Reproduction

Use the [local setup](../../dev/practice/README.md) and the recorded banks. The R120 checkpoint is `4f134d4cd3f6`. The portable policy begins with SHA-256 `2b0b757d0186`. Session `d7a1417a0519` uses level 1 of the study flag. The browser comparisons used session `4e0e18fa808d` with level 2 of the study flag, including the local preset adjustment. The current 8858 snapshot `be26c5cd5bc9` also accepts an omitted instrument on a direct bridge call. All thirteen native listening schedules match the captured ones exactly. The thirty hand readings and forty-two control pairs were identical between these two trials. The earlier listening control on 8855 is `4e5588c0207f`. A new checkout revision can change the session name. Use the printed name for captures.

~~~sh
export CONTINUONET_ROUND=120 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
CONTINUONET_SPEAK=0 .venv/bin/python -IB dev/practice/speaking_test.py
export CONTINUONET_SPEAK=2
.venv/bin/python -IB dev/practice/speaking_test.py
.venv/bin/python -IB dev/practice/speaking_controls.py
.venv/bin/python -IB dev/practice/preset_speaking.py
.venv/bin/python -IB dev/practice/harmonic_ablation.py
.venv/bin/python -IB dev/practice/time_panel.py --speaking
.venv/bin/python -IB dev/practice/speaking_listen.py
.venv/bin/python -IB dev/practice/preview.py --port 8858
~~~

Run the browser checks in another terminal with the same checkout. Chrome stays muted. The test verifies the normal Play request, worker result and timed key calls, then renders the verified contacts with the same Web Audio instrument and room.

~~~sh
node dev/practice/passage_listen.mjs 8858 passage_speak_be26c5cd5bc9.json --missing
node dev/practice/source_test.mjs 8858
.venv/bin/python -IB dev/practice/speaking_compare.py 4e5588c0207f be26c5cd5bc9
~~~
