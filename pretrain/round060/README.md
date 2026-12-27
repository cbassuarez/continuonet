# R060 · Arpeggiando from recorded performances

[Full wave with alternating strokes](http://127.0.0.1:8808/listen/return-r060-wave) · [Automatic wave](http://127.0.0.1:8808/listen/source-r060-wave) · [Circle with a repeated key across the bar](http://127.0.0.1:8808/listen/source-r060-circle) · [Recording references](recordings/README.md) · [Verification](receipt.json)

The right hand can leave its original three keys, turn higher up the keyboard and keep moving as the bass changes. It remembers how quickly the last few keys actually went down. The sound comes from the ordinary site harpsichord. Both the site worker and native player call the same research reader. Production is unchanged.

## Listen

[Full wave and alternating strokes](../../local/round060/continuonet-wave-brush.wav) lasts about 16 seconds. Listen through the bass changes at 2.60 and 4.87 seconds. The extra keyboard strokes enter around 8.24 seconds. The closing bass arrives at 12.14 seconds with ten upper strikes after the resolution, followed by roughly two seconds of ringing. [The ordinary performance](../../local/round060/continuonet-wave.wav) has the same continuous motion and ending without the extra strokes. The existing rasgueado-style gesture is still explicit. Its three sweeps are a keyboard interpretation.

| Same score and seed | What to listen for | Second reading starts |
|---|---|---:|
| [Full gesture before and after](../../local/round060/continuonet-wave-brush-comparison.wav) | R059 then R060, both with the added strokes | 10.60 s |
| [Wave before and after](../../local/round060/continuonet-wave-comparison.wav) | The new hand climbs beyond its starting octave | 8.50 s |
| [Isolate the range](../../local/round060/continuonet-range.wav) | Same new timing model, first the old grip then the new moving hand | 7.90 s |
| [Isolate the timing memory](../../local/round060/continuonet-memory.wav) | New moving hand, first with each prediction reset then with memory | 7.90 s |
| [Full circle](../../local/round060/continuonet-circle.wav) · [with strokes](../../local/round060/continuonet-circle-brush.wav) | A real lift and return at the first bass change, 97 strikes, spread ending | Single readings |

The biggest change in this example is range. The [control](controls.json) using only the new clock spans 7, 8 and 8 semitones. R060 spans 12, 17 and 15 in successive movements over the three harmonies. Only 22–35% of the keys recur four attacks later within each harmony, down from 100% in the control. The first gap is identical with or without memory. The third attack moves 2.7 ms in the wave. Subsequent decisions can change as earlier playing changes.

## What the recordings changed

The [reference guide](recordings/README.md) has exact windows, source terms, uncertainty and all negative results. The timing fit used 78 measured intervals from Stefano Ligoratti's Bach and Handel. The shared Handel test with Simone Stella produced no qualifying passage. A separate test of the same frozen weights on 489 intervals in 106 passages from 78 recordings reduced mean squared log error by 8.5% against a constant speed. Five of nine performers improved. Direction and turn effects did not earn a place in playback.

[The new clock](motion60.py) replaces the repeating 24-strike speed envelope with a regularized predictor of the next elapsed gap from the last three. Its coefficients use signed bytes with floating computation. A new bass can change tick conversion while the hand keeps elapsed time. Mandatory repeated keys get a true reset. The brisk center and dispersion come from movement statistics. Smooth compression near the physical limit keeps room to release and replay a finger. The initial arpeggiation of a combined ending and the short two-hand collecting roll share the new timing. Trill timing, metered written divisions and the alternating brush retain their own rules.

The measured movement spans informed new paths over successive positions, with at most 19 semitones between the floor and roof. That is a trajectory, never a requirement to hold all those keys together. Only octave extensions of the supplied harmony are proposed. The previous opening choice, the last motion, shared keys and the physical solver constrain the path. The [first wide version](long/player-15e6ca3b10ed.json) kept the pitches of two later resolutions but changed the voice carrying them. The solver now tries longer overlap over fewer keys and then the original grip when a full reading fails verification. Both resolutions stayed in the required voice. The choice of paths, release overlap, choice of a brisk speed and length of the seven-second continuation are engineering choices. The observations do not identify individual hands or make fast playing a general rule.

[French keyboard recordings](french/README.md) and [matched performances](continuity/README.md) supply independent listening references. The [short-spread model](entry/README.md) improved held forecasts from earlier two-key observations. Its [playback test](entry/PLAYBACK.md) found no isolated change uniquely attributable to those observations. It remains outside automatic selection. The prior [seventh-support diagnosis](support/README.md) remains open. No human preference or dance-style claim follows from the timing tests.

## What reached performance

* [Twenty-four exercises in ten conditions](long/player-8c05a98e33df.json) retained all 116 previous rolls. [Two requests](long/pairs.json) recovered a repeated-key crossing. 104 matched rolls got faster. Across the new 6,736 roll strikes the median interval was 84.8 ms. Of 240 requests, 137 played a gesture, 64 declined, 24 were plain controls and 15 had no proposal. Every decline preserved the plain reading. No required hold, directed motion, registration or written bass was lost against R059. Later tempo and accompaniment can change, including 37 readings with some change in the lower-hand or bass contacts.
* [Seam readback](long/seams.json) confirmed the four preceding attack times and recomputed the next gap after each bass change. There were 105 continuations and 15 deliberate repeat resets. All 120 agreed within 0.42 ms. On 51 continuations resetting history would have moved the next strike by more than 1 ms. Of 103 harmonies in waves, 83 used the wider path. Two trials required greater overlap and two required the compact path to preserve their cadential voice.
* [3/4 and 6/8, 68–128 BPM](clock060.json) varied the first eight gaps by at most 1.01 ms. [5,760 simulated crossings](stress.json) exercised changes of tempo. [The 44 alternating-stroke requests](sweeps.json) retained all nine previous successes. The other 35 declined safely.
* [All 400 regression cases](regression.json) kept the same performances, 403 holds and 220 directed motions. [185 native seeds and 220 UI adapter calls](accepted.json) passed without retries. The [browser worker](worker.json) matched native output on ten cases for each reader. The [saved scores](route.json) scheduled the expected events, [358 links](routes.json) resolved and [fresh Play](fresh.json) reproduced four automatic readings. The opening and interior trills stayed unchanged.
* The ordinary wave has 81 strikes in 6.97 seconds with a scheduled median of 84.4 ms. [Isolated sampler attacks](plucks.json) put its estimated sounding median near 86 ms. This is an estimate from individual keys. In the mixture the [independent detector](recordings/density.json) found 55 of 81 attacks within 18 ms, versus 0 and 35 on displaced clocks. [Spectral change](acoustic.json) was stronger near the strike than midway before it in 58 of 78 comparisons. These measures cannot establish that every attack sounds clear.

## Reproduce locally

Use the [recording study](recordings/README.md) to rebuild the statistics from the local library. Keep the R059 archive, original site checkout and local R059 server on 8807. The sealed player folder below corresponds to the checked build. Browser sessions have their own receipts.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round060
L=local/round060
Y=.venv/bin/python
$Y -IB "$D/build.py"
P="$L/player-8c05a98e33df"
for v in 059 060
do
    $Y -IB "$D/clock.py" "$v"
    $Y -IB "$D/auditions.py" "$v"
done
$Y -IB "$D/controls.py"
$Y -IB "$D/stress.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/regression.py"
$Y -IB "$D/panel.py" 060
$Y -IB "$D/long/long60.py"
$Y -IB "$D/long/audit.py"
$Y -IB "$D/long/long60.py" "$P" 9529e292080c6fb400d2e447b433058e29c4b81fe1988117ddea5d2a956782f9
$Y -IB "$D/long/audit.py" "$P"
$Y -IB "$D/long/pairs.py" player-8c05a98e33df --takes > "$D/long/pairs.json"
$Y -IB "$D/long/seams.py"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8808 --player "$P" --takes "$L/links.json"
~~~

In a second terminal use the original development site and Chrome.

~~~sh
D=pretrain/round060
node "$D/worker.mjs" 8808 "$D" 8807
node "$D/routes.mjs" 8808
node pretrain/round054/route.mjs 8808 "$D"
node "$D/fresh.mjs" 8808
node "$D/audio.mjs" 8808
node "$D/plucks.mjs" 8808
.venv/bin/python -IB "$D/acoustic.py"
.venv/bin/python -IB "$D/recordings/density.py"
.venv/bin/python -IB "$D/verify.py" --check
~~~
