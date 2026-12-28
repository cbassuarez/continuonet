# Hear the figure through the pedal

[Open the saved five Ds, moderate](http://127.0.0.1:8854/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71111&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian&t=micro&c=italian&e=0.5). The first C comes at 20.68 seconds. Compare [the whole earlier take](../../local/instrument_practice/figure/8859/whole-50.wav) with [the new take](../../local/instrument_practice/figure/8854/whole-50.wav). The recordings include the cadence. Both use the same harpsichord and room.

## Why the earlier hand sounded wrong

The saved air has five unmarked Ds. At seed 71111 and half intensity, the practice adapter changed bars 2 through 4 to 4–53, 9–853 and 64. G4 lasted 2.15 seconds, E4 lasted 2.26 seconds, and B♭3 and G4 displaced A3 and F4 for a whole 4.25-second bar. The native hand and figure checks passed. They tested a playable hand and the presence of the supplied figures. They did not detect an invented harmony where the score was silent.

The [pedal transition fit](PEDALS.md) estimated a destination **given** a change. The practice code supplied the decision to change. The fit remains available for research. This opt-in reading leaves that decision to the written input. It interprets these unmarked Ds as D minor throughout. The [current Leonarda reduction](../../dev/practice/leonarda_source.md) is a different score with a longer D and deliberate changes drawn from the solo line. This reading of the saved bass makes no claim about the only way to accompany that sonata.

## What changed in the hand

[The interval policy](figure_support.py) runs before the reader commits a key. It leaves the original figures in both keyboard scores, including long single notes. Over repeated, unchanged figures, a free harpsichord grip can renew one or two of its existing voices. With a fresh bass the two identifying intervals receive priority. When the bass fades, the octave can support the third. A low fifth struck late can temporarily become the strongest low note. The player prefers to avoid that or support it with the octave. It uses each sample's measured decay time, checks the other fingers, distinguishes simultaneous attacks from ascending lines and keeps the native retry and feasibility checks. A previous automatic cut at the next barline could invalidate the whole hand in the first bar. A hand already renewing keys inside the bar can dispense with that cut.

The timing opportunities still come from the earlier reader and [speaking study](SPEAK.md). The new interval weights are hand-set. No feedback example or private performance entered training. The organ can hold its chord without repeated harpsichord attacks. The viol, explicit masks, off control and section reader bypass this trial. The changes stay in the practice adapter, with one shared reader for performance.

## Checks

| Seed 71111 | Off | Sparse | Moderate | Rich | Florid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier upper attacks | 7 | 20 | 24 | 28 | 40 |
| New upper attacks | 7 | 22 | 28 | 34 | 40 |
| Longest interval without a new upper attack, seconds | 4.40 | 2.82 | 1.82 | 2.12 | 1.51 |
| Seconds with A at least 12 dB above both Ds | 0.05 | 0 | 0.05 | 0.20 | 0.53 |

At every active amount, both F and A spoke afresh in each bar. All five schedules entered C3 with C4, E4 and G4. Off kept the original schedule. The moderate opening had 28 upper attacks in 20 groups. Its five bars shortened from 21.47 to 20.68 seconds under the same nominal tempo. Removing only the extra harmonies left A above both Ds for 1.70 seconds at moderate, compared with 0.05 in this trial. The level test samples the dry mapped keys every 25 ms until release, with a floor of −55 dBFS. These comparisons exclude room sound and masking. Listen to the rendered files for those.

* [Twelve seeds](../../dev/practice/figure_test.py) at four positive levels gave 5,037 verified assignments over the full trial readings. During the pedal all attacks stayed in D minor. The chord-only control left a mean longest wait of 4.33 seconds at moderate. The new mean was 2.06 seconds. Exact repetitions of three different single attacks fell from 34 of 152 opportunities to 1 of 40. Pairs remove many opportunities. Near-simultaneous strokes can still suggest the same pattern. At sparse, the mean time with the third at least 12 dB below both other pitch classes increased from 2.49 to 2.65 seconds. Seed 71107 includes a 2.15-second stretch. This is still a weakness.
* [Sixty transfer pairs](../../dev/practice/figure_transfer.py) cover two keyboards, major and minor, single and repeated basses, compound meter and explicit figures. Across 46 affected spans, outside attacks fell from 122 to zero. All 14 controls retained the same MIDI and delivered notes. Some unmasked portions of explicitly masked requests still have older divisions. Written bass pitches and score onsets survived, but the performance clock changed in all 46, bass releases in 44, and subsequent upper pitch sequences in 31.
* [Catalogue and continuation checks](../../dev/practice/figure_catalog.py) retained all 16 written Leonarda openings. Nine later passages changed. All 16 unmarked Strozzi openings changed to retain E minor. Four joined passes verified 399 contacts. The first three passes still repeat the same reading here. This pin does not include the sibling reader's later return work.

## Run locally

Use the [practice setup](../../dev/practice/README.md). The recorded trial is session `26f33c979868`, R120 `4f134d4cd3f6`, interval policy SHA-256 `69634fbfcf79b4ba41a44fe1cce079c3897dc284e1302b2fe06f9e047ceadf05`. The earlier live control is `51faa8dc553e` on 8859. The native transfer control uses the trial flags without FIGURE. The session name can change with checkout revision.

~~~sh
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1
export CONTINUONET_SLUR=1 CONTINUONET_ENTRANCE=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
CONTINUONET_FIGURE=0 .venv/bin/python -IB dev/practice/figure_transfer.py
export CONTINUONET_FIGURE=1
.venv/bin/python -IB dev/practice/figure_transfer.py
.venv/bin/python -IB dev/practice/figure_test.py
.venv/bin/python -IB dev/practice/preview.py --port 8854
~~~

With both ports serving their respective snapshots, run these from another shell with the same trial exports. The [browser capture](../../dev/practice/figure_browser.mjs) checks Play and the worker, advances the lookahead clock to collect actual sampler calls and renders them through the mounted Web Audio keyboard. It verifies existing files on repeat runs and refuses to overwrite another session.

~~~sh
node dev/practice/figure_browser.mjs 8859 51faa8dc553e
node dev/practice/figure_browser.mjs 8854 26f33c979868
node dev/practice/figure_browser.mjs 8859 51faa8dc553e whole
node dev/practice/figure_browser.mjs 8854 26f33c979868 whole
.venv/bin/python -IB dev/practice/figure_catalog.py
~~~

## What carries across the fourth barline

Listen to [Florid](../../local/instrument_practice/figure/8854/pedal-100.wav) from about 10 seconds, then [Moderate](../../local/instrument_practice/figure/8854/pedal-50.wav). The fourth bass D enters at 12.39 seconds on Florid. A3 follows at 12.46. F4 was last struck at 10.44 and is held to 13.08. It sounds afresh at 13.17. On Moderate F4 was last struck at 11.73, much closer to the downbeat at 12.47. Simply counting one F per bar loses that difference.

[The offline check](../../dev/practice/figure_mix.py) uses the five archived stereo recordings with the practice room, key releases and compressor. It looks for the four fundamentals with a Hann window every 25 ms. A second calculation adds up to the fourth partial of each note, counting coincident Ds once and rejecting bands within 34 Hz of a harmonic of a competing pitch class. Compare the longest continuous span with F at least 12 dB below both D and A while each of those exceeds −55 dBFS. Values are seconds for 100 ms windows.

| Measurement | Off | Sparse | Moderate | Rich | Florid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fundamentals | 3.200 | .050 | .025 | .025 | .075 |
| Including selected overtones | 3.975 | .125 | .050 | .100 | .650 |

On Florid, including the overtones flags 12.51–13.16 seconds at all three tested floors and both 100 and 150 ms window widths. The fundamentals give a much shorter interval. The overtones reinforce the impression of the fifth in this window, but the measured size depends strongly on the bands. The [complete report](../../local/instrument_practice/figure/mix/report.json) includes all spans and settings. Shared partials, decay and compression prevent exact separation of the voices at the output. The other session's individually rendered pitch-class levels answer a different question. Only archive checks ran for [the separate rendering proposal](../../dev/practice/figure_wet.mjs).

Use the saved air for diagnosis only. Evaluate whether the third carries across an incoming bass attack, the timing of its last strike, and the next contact separately on independent material. Preserve explicit suspensions and omissions.
