# R064 · Turns inside a moving chord

[Local player](http://127.0.0.1:8813/labs/continuonet/) · [What the hand plays](move/README.md) · [Pretraining and adaptation](line/README.md) · [Precision](precision/README.md) · [Evidence checks](verify.py)

A continuous roll can sweep across the hand, return early, and take a different path through the next chord. The same player chooses and realizes the gesture in ordinary Play and when prompted. The two listening references informed the musical questions only. Neither recording supplied examples, labels, measurements or a criterion for selecting weights. The released site and its controls are unchanged.

## Listen

These are ordinary performances of the local instrument. Each short clip contains two passes separated by a pause. The first five compare R063 then R064 on the same seed, with all 186 attack times and partner notes matched in the selected windows. The last two compare the *same R064 player* with only two previous movements visible to the predictor, then up to eight. This cut is made only in a [test process](move/remember.py).

| Comparison | Second pass | In the player |
|---|---:|---|
| [Across the bass change](../../local/round064/continuonet-r064-through-path.wav) | 3.50 s | [Across three chords](http://127.0.0.1:8813/listen/source-r064-through) |
| [Returning by groups](../../local/round064/continuonet-r064-together-path.wav) | 3.73 s | [Joined strokes](http://127.0.0.1:8813/listen/source-r064-together) |
| [Before G major](../../local/round064/continuonet-r064-major-path.wav) | 3.41 s | [Major](http://127.0.0.1:8813/listen/source-r064-major) · [Minor](http://127.0.0.1:8813/listen/source-r064-minor) |
| [Approach to a promised voice](../../local/round064/continuonet-r064-binding-path.wav) | 3.00 s | [Full approach](http://127.0.0.1:8813/listen/source-r064-binding) |
| [Repeat across the bar](../../local/round064/continuonet-r064-repeat-path.wav) | 6.37 s | [Hear the crossing](http://127.0.0.1:8813/listen/source-r064-repeat) |
| [History on the repeat](../../local/round064/continuonet-r064-repeat-memory.wav) | 6.91 s | 24 of 108 lead pitches differ in the full roll |
| [History with grouped strokes](../../local/round064/continuonet-r064-together-memory.wav) | 7.53 s | 10 lead pitches differ in the full roll |

Also hear [both thirds over G](../../local/round064/continuonet-r064-thirds.wav), the [final flourish](http://127.0.0.1:8813/listen/source-r064-flourish), [a neighbor across the bar](http://127.0.0.1:8813/listen/source-r064-neighbor), and [the circle control](http://127.0.0.1:8813/listen/source-r064-circle) which remains identical. The two cadences keep G above A♭ and across the arrival over G. F goes to D and C to B or B♭.

## Scope

* The predictor uses a sequence of intervals, distinct from the earlier studies of memory over chords. It changes the direction of a roll already chosen by the player. On the [first 384 requests](move/ordinary.json), exact periodic 16-stroke windows dropped from 60% to 18% in matched waves, with the same median range of an octave. Runs in one direction were also a little less frequent.
* [Seven panels](move/README.md) retained all 449 rolls in 2,112 paired calls. Outside these panels, [400 regressions](regression.json) matched, and [185 native and 220 adapter checks](accepted.json) passed. The [elapsed clock](clock064.json) kept the first eight intervals within 1.01 ms across tempos and meters.
* All nine [prompt checks](takes.json) produced the same notes and hands as the corresponding ordinary choice. The [worker](worker.json) and [fresh Play](fresh.json) matched native MIDI. The [saved player](route.json) drew notation and scheduled the target notes through the real sampler. All [395 example links](routes.json) resolve locally. These results do not establish listening preference.

## Reproduce

Use the existing local banks and R063 captures. The sealed player runs independently of the research banks. From the repository root run the following steps for a full comparison.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round064
L=local/round064
P=$L/player-c956bab5dc95
for f in extract64 fit64 evaluate64 sensitivity64
do
  $Y -IB "$D/line/$f.py"
done
$Y -IB "$D/build.py"
$Y -IB "$D/move/capture64.py" 063 new
for group in ordinary fresh long new
do
  $Y -IB "$D/move/capture64.py" 064 "$group"
  $Y -IB "$D/move/audit64.py" "$group"
done
for group in draw1 draw2 draw3
do
  for version in 063 064 compare
  do
    $Y -IB "$D/move/draw64.py" "$version" "$group"
  done
done
for version in 063 064
do
  $Y -IB "$D/move/handoff.py" "$version"
  $Y -IB "$D/auditions.py" "$version"
done
$Y -IB "$D/move/guard.py"
$Y -IB "$D/move/remember.py"
for f in train measure played plate
do
  $Y -IB "$D/precision/$f.py"
done
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/clock.py" 064
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8813 --player "$P" --takes "$L/links.json"
~~~

In another terminal with R063 on 8811, use the browser checks below. Use `--check` for new captures without replacing the existing [receipt](receipt.json).

~~~sh
D=pretrain/round064
node "$D/worker.mjs" 8813 "$D" 8811
node "$D/routes.mjs" 8813
node "$D/fresh.mjs" 8813
node pretrain/round054/route.mjs 8813 "$D"
node "$D/audio.mjs" 8813
.venv/bin/python -IB "$D/verify.py" --check
~~~
