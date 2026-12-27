# R056 · Two pulses or three?

[Play the research checkpoint](http://127.0.0.1:8805/labs/continuonet/) · [R055](http://127.0.0.1:8804/labs/continuonet/) · [Run plan](PLAN.md) · [Receipt](receipt.json)

A 6/8 bar and a 3/4 bar can occupy the same amount of time. The player now remembers two dotted quarters in one and three quarters in the other, and restarts its observations at the next downbeat after a short bar. The new [trained predictor](pulse/README.md) changes which upper voice moves and how it divides the time. The accent tests still do not show a convincing dance pulse.

## Listen

* [Compare 3/4 then 6/8](../../local/round056/continuonet-meter.wav). The same F major ground, seed 541080, at 80 quarter notes per minute. Four bars each, beginning at 0 and 9.65 seconds. The openings coincide. Listen just before the third bar, around 3.9 and 13.55 seconds. The second version fills the space before the bass changes. There are 32 and 53 total strikes. This example demonstrates the effect of the clock correction. The grid control alone makes the same choices here. [Full 3/4](http://127.0.0.1:8805/listen/return-r056-fixed-three) · [Full 6/8](http://127.0.0.1:8805/listen/return-r056-fixed-two)
* [Hear the effect of the weights](../../local/round056/continuonet-compound.wav). D minor, 6/8 throughout, seed 541258. First the grid correction, then the fine-tuned predictor. The same B-flat bass gets nine upper attack groups in each. Listen at 2.25 and 7.40 seconds. [Method and limitations](accent/README.md)
* [Adaptive clock in 3/4](http://127.0.0.1:8805/listen/return-r056-live-three) · [Adaptive clock in 6/8](http://127.0.0.1:8805/listen/return-r056-live-two). These are complete saved performances with the ordinary clock, independently checked in the browser worker. Fresh multi-pass Play draws a new seed.

## What changed

| Measurement | R055 | R056 |
|---|---:|---:|
| [Observed complete pulses on ten new lines](transfer/README.md) | 561/924 | 924/924 |
| Upper attacks differ across 20 ordinary meter pairs | 1 | 13 |
| [Schedules differ across 12 fixed-clock meter pairs](pairs.json) | 2 | 10 |
| Dance title alone changes performance in the same meter | 0/48 | 0/48 |
| [Directed cases with literal 763–853 crossings](trials/README.md) | 128/128 | 128/128 |
| Both complete harmonies sustained 80 ms with that key | 87/128 | 87/128 |

The grid control and trained player give the same count of changed fixed-clock pairs, but the trained player changes nine of the twelve 6/8 schedules relative to the grid control. New notes are insufficient to establish the requested character. The [equal-count diagnostic](accent/README.md) found few evenly spaced three-attack options and none selected in the 16 complete divisions where that class led the forecast. This is the next constraint on musical transfer.

The [first build](initial/regression.json) lost one leading motion on a returning F minor passage. The [repair](resolve56.py) prioritizes a reachable continuation with the original leading function after a change of inversion. When ornamenting a seventh before a written arrival, a stationary support can ring slightly longer through the return of the common tone before fingering is finalized. [Case 9](transfer/README.md) regained an 80.77 ms grip with the actual crossing G, up from 28.13 ms. This rule also acts in simple meters. The initial case informed its repair.

* [400 regression jobs](regression.json) passed with all 220 directed marks and 403 held joins. Five performances changed, including four in 2/4. The panel contains 381 jobs in 2/4.
* [318 gesture requests](trials/README.md) passed physical checks. Of 63 changes, 36 came from resolution rules. Eight repeated settings replace the descending tenor with a rising leading voice. All 334 current marked motions and all 428 current promised entries sound. Three combined endings now decline and two other treatments now play. The same 41 joins still fall short of 80 ms on at least one side.
* [185 native requests and 220 site-adapter requests](accepted/README.md) still played. The three changes concern one 12/8 bass. [Browser worker](worker.json), [four saved scores](route.json), [330 local links](routes.json), [six fresh Play checks](live.json), [replay of the actual multi-pass jobs](replay.json) and [site sampler](audio.json) passed. The first unsaved check incorrectly assumed that two-pass Play honored the one-pass seed override. The corrected check replays the actual winning requests independently. No production files or public deployment changed.
* [Dance experiment](dance/README.md) covered 2,769 bars in 39 movement selections. At equal density the title effect reversed on both keyboard passacailles and both siciliennes. In 19 of 20 sicilienne cases with no second-pulse reattack an upper key continued to sound. [Broken-chord experiment](rolls/README.md) found 762 eligible successors, but run duration and shape failed to predict continuation reliably. Neither experiment changes deployment or introduces a title-specific rule.

## Reproduce

Use the existing local archive, pinned R055 player and Python environment. The build verifies the parent and trained assets. The first two builds preserve the failed early study. The grid build is an ablation. All ordinary callers of the final checkpoint use the same reader.

~~~sh
D=pretrain/round056
Y=.venv/bin/python
$Y -IB "$D/pulse/scan.py"
$Y -IB "$D/pulse/fit.py"
$Y -IB "$D/build.py" --initial --grid
$Y -IB "$D/build.py" --initial
$Y -IB "$D/build.py" --grid
P=$($Y -IB "$D/build.py")
$Y -IB "$D/regression.py"
for arm in old grid candidate compare
do
    $Y -IB "$D/pairs.py" "$arm"
done
$Y -IB "$D/accent/check.py"
$Y -IB "$D/accent/reach.py" candidate
$Y -IB "$D/accent/reach.py" grid
$Y -IB "$D/auditions.py"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8805 --player "$P" --takes local/round056/links.json
~~~

See the linked study folders for the separate replay, transfer and corpus commands. With R055 still on 8804, use another shell for browser checks.

~~~sh
D=pretrain/round056
node "$D/worker.mjs" 8805 "$D"
node "$D/routes.mjs" 8805
node pretrain/round054/route.mjs 8805 "$D"
node pretrain/round056/audio.mjs 8805
node --input-type=module -e 'await import("./pretrain/round056/live.mjs");process.exit(0)' live 8805
.venv/bin/python -IB "$D/replay.py"
.venv/bin/python -IB "$D/verify.py"
~~~
