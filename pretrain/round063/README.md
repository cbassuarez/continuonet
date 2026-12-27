# R063 · Speed inside a continuous roll

[Play the local instrument](http://127.0.0.1:8811/labs/continuonet/) · [Movement study](sweep/README.md) · [Recording study](pace/README.md) · [Integrity checks](verify.py)

The moving right hand can accelerate and relax within a single chord. It remembers its actual recent timing when the bass changes. Ordinary Play and a request for the same gesture produce identical MIDI and fingering in all nine examples. The musical prompt in [the plan](sweep/PLAN.md) guides the design of one reader. No extra page control or supplied listening material is needed. The released player and site are unchanged.

## Listen

Each paired WAV plays R062 followed by R063. All leading pitches and their simultaneous partners in these windows match, as do the requested figure, instrument and seed. The player's subsequent tempo and releases can respond. These are examples selected to make the change audible. The original up and down pattern can still sound repetitive.

| Ordinary performance | Same groups | R063 begins | In the instrument |
|---|---:|---:|---|
| [Through the bass change](../../local/round063/continuonet-through-time.wav) | 47 | 4.77 s | [Follow the hand](http://127.0.0.1:8811/listen/source-r063-through) |
| [Three successive dyads](../../local/round063/continuonet-together-time.wav) | 54 | 5.30 s | [Watch at 4.39–4.54 s](http://127.0.0.1:8811/listen/source-r063-together) |
| [Repeat through the bar](../../local/round063/continuonet-repeat-time.wav) | 74 | 7.10 s | [Watch at 3.32 s](http://127.0.0.1:8811/listen/source-r063-repeat) |
| [Circle](../../local/round063/continuonet-circle-time.wav) | 59 | 5.75 s | [Follow the return](http://127.0.0.1:8811/listen/source-r063-circle) |
| [Neighbor](../../local/round063/continuonet-neighbor-time.wav) | 70 | 6.75 s | [Follow the crossing](http://127.0.0.1:8811/listen/source-r063-neighbor) |

Hear [both thirds](../../local/round063/continuonet-thirds.wav) over G, or play [major](http://127.0.0.1:8811/listen/source-r063-major), [minor](http://127.0.0.1:8811/listen/source-r063-minor), [the final flourish](http://127.0.0.1:8811/listen/source-r063-flourish) and [the promised destination](http://127.0.0.1:8811/listen/source-r063-binding) in context. G remains physically held as the bass drops from A♭ to G and the other upper voices move to B or B♭ and D.

## What changed

* Of 304 corresponding groups in the five [sampler windows](audio.json), 231 shifted by more than 10 ms. In the [ordinary comparison](sweep/variation.json) median spacing stays near 84 ms. The width of its middle half goes from 6.16 to 15.32 ms. The faster and slower stretches follow seconds, with the bass supplying the harmonic boundary. This says nothing about written inégales. Discrete trills retain their existing rule.
* The [clock probe](clock063.json) compares 3/4 and 6/8 at 68, 80, 104 and 128 bpm. The first eight gaps vary by up to 1.01 ms. A second probe adds the same ninth-stroke partner within half a millisecond across all eight conditions.
* [1,008 comparisons](sweep/README.md) preserved previous supported gestures. [400 regression outputs](regression.json) were unchanged. [185 accepted readings](accepted.json) include 14,367 key contacts. All 220 adapter checks and the invalid figure test passed.
* The [worker](worker.json) and [fresh Play](fresh.json) matched native MIDI. [Saved playback](route.json) showed notation and scheduled the expected notes through all nine targets. [386 listening links](routes.json) resolve on this checkpoint. These checks do not establish listening preference.

## Reproduce

Use the local banks, existing R062 captures and checkpoint, and the original site checkout configured for earlier rounds. Running from the sealed archive needs no recordings. The measurement and fit steps reproduce the study.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round063
L=local/round063
P=$L/player-f935c7c44662
for study in measure63 integrity fit63 describe63
do
  $Y -IB "$D/pace/$study.py"
done
$Y -IB "$D/build.py"
$Y -IB "$D/sweep/panel.py" 062 fresh
for group in ordinary long fresh
do
  $Y -IB "$D/sweep/panel.py" 063 "$group"
  $Y -IB "$D/sweep/compare.py" "$group"
done
for version in 062 063
do
  $Y -IB "$D/sweep/handoff.py" "$version"
  $Y -IB "$D/auditions.py" "$version"
done
$Y -IB "$D/sweep/variation.py"
$Y -IB "$D/sweep/test63.py"
$Y -IB "$D/stress.py"
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/clock.py" 063
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8811 --player "$P" --takes "$L/links.json"
~~~

In a second terminal with R062 running on 8810, run these checks. Use `--check` to validate a new capture without replacing the [receipt](receipt.json) for this one.

~~~sh
D=pretrain/round063
node "$D/worker.mjs" 8811 "$D" 8810
node "$D/routes.mjs" 8811
node "$D/fresh.mjs" 8811
node pretrain/round054/route.mjs 8811 "$D"
node "$D/audio.mjs" 8811
.venv/bin/python -IB "$D/verify.py" --check
~~~
