# R062 · A changing right hand over a moving bass

[Local instrument](http://127.0.0.1:8810/labs/continuonet/) · [Previous player](../round061/README.md) · [Reader identity](candidate.json) · [Verification](verify.py)

A free moving passage can double back before the top and take two fresh keys together in mid-sweep. The same reader chooses and executes the gestures in ordinary Play and accepts musical instructions. The instruction changes what the player attempts. There is no separate listening player or interface switch. The playing directions are in [the motion plan](motion/PLAN.md). Both supplied recordings remain listening references only. No samples, note extractions, timing templates, fit, selection score or evaluation from them entered this checkpoint.

## Listen

All eight [examples](takes.json) originate in ordinary Play. Follow a link for the complete realization, or use a short local comparison.

| Example | What to listen for |
|---|---|
| [Three moving dyads](http://127.0.0.1:8810/listen/source-r062-together) | From 4.362 to 4.532 seconds the moving line takes three partners on successive strokes. [Comparison](../../local/round062/continuonet-together-group.wav) with the second pass at 3.30 s. |
| [Through three bass notes](http://127.0.0.1:8810/listen/source-r062-through) | A neighbor over the change, with joined strokes at 3.407 and 5.802 s. [Group comparison](../../local/round062/continuonet-through-group.wav) with the second pass at 4.73 s. [Earlier and current turns](../../local/round062/continuonet-turns.wav) with R062 at 7.18 s. |
| [Another crossing](http://127.0.0.1:8810/listen/source-r062-neighbor) | The same seed gives different partners and timing on another ground. [Group comparison](../../local/round062/continuonet-neighbor-group.wav). |
| [Major G](http://127.0.0.1:8810/listen/source-r062-major) and [minor G](http://127.0.0.1:8810/listen/source-r062-minor) | After the opening roll, G–C–F over A♭ moves to G–B♮–D or G–B♭–D with G in the bass. The joint sound lasts 1.979 s on approach and 2.807 or 1.864 s after arrival. [Compare the two](../../local/round062/continuonet-thirds.wav) with the second pass at 6.15 s. |
| [Closing flourish](http://127.0.0.1:8810/listen/source-r062-flourish) | The player turns during the opening arpeggiation and ornaments the closing chord. |
| [Circular motion](http://127.0.0.1:8810/listen/source-r062-circle) and [later binding](http://127.0.0.1:8810/listen/source-r062-binding) | Unchanged MIDI relative to R061. The latter protects a later voice lost in the first experiment. |

In the group comparisons the first performance inhibits the learned joins in a test process. The second is ordinary Play. A different grip can also change releases and later timing. A separate [sampler check](audio.json) deletes one partner at a time, keeping everything else fixed. Across nine partner contacts in five examples the first 67 ms of sound changed by 51–68% of the complete signal in RMS amplitude. The preceding 175 ms differed by under .000001 of full scale. This establishes a change in the rendering. Closely spaced attacks can still sound fused. The long movement can still sound cyclic.

## Evidence and limits

* [Human contacts](contacts/README.md) were too sparse to learn a frequency of groupings from long recorded sweeps. [Written groups](written/README.md) support predicting clusters well above a constant prior. The small gains over a recent count and the value of adaptation are uncertain. Early turns follow composed motion rules. These are research decisions.
* [Playing tests](motion/README.md) include 384 ordinary and 240 mixed calls. Of 46 ordinary rolls, seven add partners, three do so several times and two do so on multiple bass notes. The revisions retained the earlier directed resolutions, obligations, registration and support. Three inherited right-hand motion warnings are independently verified handoffs to the left thumb.
* [Timing](clock062.json) holds the same beginning across 3/4 and 6/8 at 68, 80, 104 and 128 bpm. Eight ungrouped prefix gaps each vary by at most 1.01 ms. In a second probe the ninth stroke adds C5 in all eight conditions within 0.4 ms. The first seed in a fresh range proposing an early addition was chosen specifically to exercise this decision.
* All [400 previous regression calls](regression.json) are unchanged including the contact records. The [accepted set](accepted.json) passes 185 native readings, 14,367 key contacts, 220 single-try adapter calls and the existing invalid figure check.
* The [worker](worker.json) reproduced the native MIDI. [Fresh Play](fresh.json) agreed on all eight examples. Explicitly repeating the automatically chosen musical plans gives identical MIDI and fingering for those eight, including the two unchanged controls. [Saved playback](route.json) schedules the same notes through each target and shows the score. All [377 links](routes.json) resolve. Browser correctness does not constitute a listening preference.

## Reproduce with the existing local banks and R061 checkpoint

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round062
L=local/round062
P=$L/player-4ee006a8a26f
$Y -IB "$D/contacts/collect.py"
$Y -IB "$D/written/extract.py"
$Y -IB "$D/written/fit.py"
$Y -IB "$D/written/sensitivity.py"
$Y -IB "$D/build.py"
for v in 061 062
do
  $Y -IB "$D/motion/run.py" "$v" long
  $Y -IB "$D/motion/run.py" "$v" ordinary
  $Y -IB "$D/auditions.py" "$v"
done
$Y -IB "$D/motion/audit.py" long
$Y -IB "$D/motion/audit.py" ordinary
$Y -IB "$D/motion/handoff.py" 061
$Y -IB "$D/motion/handoff.py" 062
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/clock.py" 062
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8810 --player "$P" --takes "$L/links.json"
~~~

In a second terminal, with R061 still on 8809, run the browser checks. The receipt describes a particular run. The verifier accepts minor audio and timing differences in a new run with `--check`.

~~~sh
D=pretrain/round062
node "$D/worker.mjs" 8810 "$D" 8809
node "$D/routes.mjs" 8810
node "$D/fresh.mjs" 8810
node pretrain/round054/route.mjs 8810 "$D"
node "$D/audio.mjs" 8810
.venv/bin/python -IB "$D/verify.py" --check
~~~
