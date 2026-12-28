# Local R115 listening checkpoint

This is the opt-in practice mount of sealed reader bf8c2b1df795. The old R106 checkpoint and the site are separate. Start the new preview from the checkout root.

~~~
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/preview.py --port 8853
~~~

## Pedal points

Open [the old five unfigured Ds](http://127.0.0.1:8853/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71102&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian) and press Play. The address retains character 71102 with playing seed 71111 for comparison. Selecting Leonarda from the catalogue loads a different edition with written changes drawn from the violin cue. Those changes remain intact.

The [pedal model](../../pretrain/instrument_practice/PEDALS.md) can move one part while another finger stays. Here the right hand answers the second D with a fourth resolving to a third at 4.33–6.54 seconds, a ninth resolves to the octave at 8.74–10.91, and a short run in bar four leads into a return at 17.39. The last bar rings for four seconds. A key release is audible before bar two. Listen to the whole span. This interpretation has no recorded soloist.

The local archive under local/instrument_practice pairs the same R115 reader, samples and address in adecad9a9889 and 267186624096. Each plain-pedal.wav contains a complete take. The later folder also has plain-pedal-pair.wav. The new opening starts at 21.97 seconds in that pair. The excerpt fades only the final 90 ms of each cut. [Browser capture](plain_pedal.mjs), [native schedule and physical checks](pedal_test.py), [audio checks](plain_pedal_audio.py) and [historical evidence](PEDAL_SOURCES.md) describe different parts of the test.

An additional take at playing seed 71136 was selected for its short maximum gap in the harpsichord panel. The voice moves before the second bass entry and continues within the final bar. The saved recording is plain-pedal-71136.wav in the same folder. The two takes have different routes and both survive saving and reopening.

## Other changes in this mount

* The [paired pickup readings](pickup_dances.js) keep an incomplete last bar beside its pickup when returning. The two halves of a binary dance both repeat. The Rondeau remembers A through B and C. The section reader restores the preceding physical hand and the correct statement history separately.
* The [recorded viol release](../../pretrain/instrument_practice/viol_signal.md) preserves the sampled onset and adjusts the splice of some short stopped notes. In Siciliana-release-pair.wav the same scheduled excerpt plays twice. The second begins at 8.79 seconds. The first affected note is audible around 3.10 and 11.89 seconds.
* Gavotta's second B strain at seed 71102 has a verified 84 ms lift and 11 added rank attacks. The R106 comparison still uses the Rondeau. The change of example follows a change in pickup and repeat timing.

## Checks

For the pedal checkpoint run the following against port 8853. Use the first twelve characters of your running session in place of 267186624096. The audio pairing needs the local control archive. The two captures replay the original address from efc26d6fb775. A fresh preview may have a different identifier if the enclosing checkout changed.

The full browser, recorded sample, return and source-link checks passed on 39ff343e0f7e. Only the pedal planner and the corresponding checkpoint metadata changed between that run and the current meter correction. Run the other browser commands from [the practice instructions](README.md) and the viol release test before invoking the full verifier without the pedals flag.

~~~
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/upbeat_test.py --catalog
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/pedal_prior_test.py
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/pedal_transfer.py
node dev/practice/pedal_meter.mjs 8853
node dev/practice/plain_pedal.mjs 8853
node dev/practice/plain_pedal.mjs 8853 71136
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/verify_practice.py --port 8853 --pedals
.venv/bin/python -IB dev/practice/plain_pedal_audio.py adecad9a9889 267186624096
~~~

The complete browser verification also uses the following commands after all captures, including check.mjs with the pedal and returns flags.

~~~
node dev/practice/viol_release_test.mjs 8853
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/pedal_test.py "" 267186624096
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/verify_practice.py --port 8853
.venv/bin/python -IB dev/practice/pairs.py 267186624096
~~~
