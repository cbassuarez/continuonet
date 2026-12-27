# R059 · The fingers carry the arpeggio across the bar

[Play the new wave](http://127.0.0.1:8807/listen/source-r059-wave) · [Original player UI](http://127.0.0.1:8807/labs/continuonet/) · [Previous checkpoint](http://127.0.0.1:8806/listen/source-r058-wave) · [Research plan](PLAN.md) · [Verification](receipt.json)

The bass changes underneath a moving right hand. The fingers gather speed and relax on their own clock. The first three harmonies of the ordinary wave now carry 28, 25 and 25 attacks in just over seven seconds. Listen for the change under the hand around 2.60 and 4.88 seconds. The last bass arrives at 12.11 seconds. The closing shake starts after the resolution and leaves the final chord to ring for another two seconds.

## Listen

Each short comparison plays R058 first, then R059 after 600 ms of silence. Both readings use the same score, seed, school and sampler. Playing earlier in a phrase can change later timing. The score links open the ordinary new performance.

| Listen to both | Second clip begins | What to follow | New score |
|---|---:|---|---|
| [Continuous arpeggiation](../../local/round059/continuonet-wave-comparison.wav) | 8.50 s | 54 → 78 attacks. The first changes of harmony come under the moving hand. | [Wave](http://127.0.0.1:8807/listen/source-r059-wave) |
| [Opening tremblement](../../local/round059/continuonet-opening-comparison.wav) | 2.70 s | Same ten keys. Time from first to last drops from 995 to 774 ms. | [G minor](http://127.0.0.1:8807/listen/source-r059-opening) |
| [Inner trill](../../local/round059/continuonet-trill-comparison.wav) | 3.70 s | Listen 0.87 s into each clip for fingers 3 and 4 alternating on A and B♭ under D. Nine strikes in 867 → 672 ms. | [Dominant at 5.78 s](http://127.0.0.1:8807/listen/source-r059-trill) |
| [Final chord](../../local/round059/continuonet-ending-comparison.wav) | 4.45 s | The tonic lands 0.75 s into each clip. The upper voice moves eight times, then ten on the second reading. | [Closing flourish](http://127.0.0.1:8807/listen/source-r059-wave) |

[Full wave](../../local/round059/continuonet-wave.wav) · [Wave with added alternating sweeps](../../local/round059/continuonet-wave-brush.wav) · [Full circle](../../local/round059/continuonet-circle.wav) · [Circle with added sweeps](../../local/round059/continuonet-circle-brush.wav)

The versions with sweeps add one explicit keyboard gesture. Hear it at 7.16 s on the [wave score](http://127.0.0.1:8807/listen/return-r059-wave) and 11.52 s on the [circle score](http://127.0.0.1:8807/listen/return-r059-circle). On the latter, the repeated pitch across the earlier bass change gets 68.6 ms to reset. The circle has 93 rolling attacks and finishes with a spread.

## Meter, touch and evidence

The [builder](build.py) changes physical proposals in the one research reader. The [elapsed clock](free59.py) carries the next intended attack and progress through an unequal speed curve in absolute time. It uses the new tempo only when converting into the current slot's ticks. A strike too close to the edge can move into the next harmony. Repetition requires a real lift. A neighbor may stay down into the next bar. Earlier free fingers lift in time for the incoming grip. No additional UI or playback retiming is involved.

[Changing tempo](clock059.json) from 68 to 128 BPM in both 3/4 and 6/8 moved any of the first eight gaps by at most 1.27 ms. On [R058](clock058.json) the largest range was 38.82 ms. The full phrase can still change as time available to the hand changes. In the ordinary wave the median gap fell from 134 to 89 ms. The number of gaps within 2 ms of the one two places earlier fell from 49/51 to 16/75. A [separate clock stress test](stress.json) spans 5,760 boundaries in 384 simulations of sixteen changing harmonies each. It checks elapsed time and key lengths alone.

* [Long passages and endings](long/README.md) cover 240 calls per reader on 12 familiar designs. All 94 matched rolls got faster, with more notes. Across all delivered rolls the median gap fell from 130 to 87 ms. All 16 matched closing shakes got faster. Interior gaps pooled across closings fell from 119 to 85 ms. The combined wave and shake was slower at 106 ms in the new build. The 22 gains and three losses are listed [by component](long/pairs.json). A repeated crossing at indices 20 and 21 and a flourish at 20 now decline. Earlier fingers would change for that flourish. All 66 declines preserve their current plain reading. Two exercises still lack full approach support with the particular held seventh.
* [Ordinary trills](shake/README.md) are matched after generation. All 14 qualifying pairs got faster with the same fingers and pitches. The existing attack predictor still hears the preceding attacks. The [speed fit](fit.json) estimates median and lower quartile of the median gap per gesture from 85 ACoRD alternations and 211 Couperin examples in the local timing bank. The latter represent four sources by one performer. Moving toward the brisk quartile, the smooth minimum for key recovery, the sweep envelope and the choice of how many closing strikes to attempt are editorial. The new work is timing calibration on pretrained models. There was no new gradient training or human preference fit.
* [Short arpeggios](grips.json) measure three fresh keys rendered as a free break in the same request, slot and pitch order. In 81 matches the median interval fell from 228 to 79 ms. Of these 77 got shorter. Eight have gaps equal within 2 ms, down from 64. Measured single spreads, deliberately written divisions, protected preparations and the historical Diruta subdivision keep their own rules. [699 sustained rises](pace/README.md) support varied short timing. There was no six-strike single-harmony run in the training subset to establish long-wave speed.
* [Alternating sweeps](panel-059.json) now vary their two internal gaps and the hand lift on each stroke. Nine of 44 requests played, retaining the earlier seven. All 35 declines and 44 off controls retained the ordinary reading. The player has no new rule for starting these automatically. The [earlier measured grips](../round057/brush/README.md) provided no clear reversal examples.
* [Matched dance trials](transfer/README.md) changed zero of 32 pairs when only the title changed. [The written timing study](dance/README.md) found worse prediction for the held keyboard passacailles and siciliennes with title. On [8,819 held key opportunities](contacts/README.md) the metrical benefit to a reattack prediction reversed on one work when test musicians were excluded. These new studies supply no automatic title or renewal bias.

[All 400 regression requests](regression.json) preserved the required 403 joins and 220 directed motions. 312 readings retained identical MIDI, timing, hands, actions and written events. All [185 delivered native seeds and 220 site responses](accepted.json) played without retries and the invalid figure still failed at note index one. The [browser worker](worker.json) reproduced both checkpoints' ten takes. [Fresh Play](fresh.json) reproduced all four unrequested featured readings. [348 saved links](routes.json) resolved. [Ten score checks](route.json) captured the physical schedule through the selected event in each. The saved-take codec rounds to within 2.5 ms.

The [recordings](audio.json) use the site sampler at native times. The [spectral check](acoustic.json) compares the largest positive spectral change near an expected strike with the midway point before it. In the new wave, 42 of 75 isolated comparisons were stronger at the strike. Overlapping sounds make this a weak onset detector. The measurements do not establish clarity or listener preference. All work remains local. The inherited [credits and terms](../../player/SOURCES.md) apply.

## Reproduce

Start from the pinned local R058 player, existing study archives and site checkout. The substudies linked above include their extraction and validation commands. Use the separate [shake](shake/README.md), [long](long/README.md) and [title](transfer/README.md) replay instructions before verification. The two local checkpoint servers must use the indicated ports. The receipt binds the captured artifacts to this run. A new server session or fresh sampler render may change file hashes.

~~~sh
D=pretrain/round059
Y=.venv/bin/python
P=local/round059/player-eb77261b36e2
$Y -IB "$D/fit.py"
$Y -IB "$D/build.py"
$Y -IB "$D/regression.py"
$Y -IB "$D/grips.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/panel.py" 059
$Y -IB "$D/stress.py"
for version in 058 059
do
    $Y -IB "$D/clock.py" "$version"
    $Y -IB "$D/auditions.py" "$version"
done
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8807 --player "$P" --takes local/round059/links.json
~~~

With R058 on port 8806, run the following in another terminal.

~~~sh
D=pretrain/round059
node "$D/worker.mjs" 8807 "$D" 8806
node "$D/routes.mjs" 8807
node pretrain/round054/route.mjs 8807 "$D"
node "$D/fresh.mjs" 8807
node "$D/audio.mjs" 8807
.venv/bin/python -IB "$D/acoustic.py"
.venv/bin/python -IB "$D/verify.py"
~~~
