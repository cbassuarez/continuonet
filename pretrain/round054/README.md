# ContinuoNet R054 · Playing through the bar and after the last bass

[Play locally](http://127.0.0.1:8803/labs/continuonet/) · [Current guarded reader](../round055/README.md) · [Verification](receipt.json)

R054 fits upper attack timing on actual closing chords and the continuation of a broken-chord figure on written examples. The same reader can plan a gesture across a bass change or give the last chord a distinct shape. The ordinary player makes these choices without a UI control. R055 adds protections after the [regression](regression/README.md) and [new lines](trials/README.md) exposed two lost melodic strands and a later chord losing simultaneous support.

## Listen

* [Complete automatic take](../../local/round054/continuonet-through.wav) · [Follow its score](http://127.0.0.1:8803/listen/return-r054-auto-54349). A moving fan carries an auxiliary across the first bass change. A wave and short shake unfold over the last tonic.
* [Compare four long gestures](../../local/round054/continuonet-rolling.wav). In the first, 96 upper attacks trace four changing harmonies in 12.83 seconds. The octave arc, rising cycle and displaced center follow.
* [Hear the barline](../../local/round054/continuonet-elisions.wav). First the undivided chord, repeat and neighboring figure, then the same choices inside a wave.
* [Hear five final chords](../../local/round054/continuonet-endings.wav). At 0, 6, 12, 18 and 24 seconds the same approach leads to the ordinary grip, a delayed spread, a short neighbor, a shake and a wave collecting into a shake. The last three add 2, 8 and 16 attacks to the actual final chord.

All are original exercises rendered with the local site's keyboard from saved, decoded performances. The [listening guide](../round055/LISTEN.md) uses the same performances verified on R055. Candidate archives stay internal. Neither the published model nor the site was modified.

## What was learned

* [Closing performance](terminal/README.md) and [training](close/README.md). Of 175 recorded takes, 173 have verified terminal tonic anchors. The marginal class law uses 105. Four width groups learned from 27 three-key spreads beat ordinary roll timing on 12 and 9 held endings. Older history was unreliable under performer exclusion. The three degrees of elaboration share one class. Their relative frequencies and contours are authored choices.
* [Broken chords](rhythm/README.md). Use the fitted marginal restricted to four rotations for the reversing wave. A retained rank pattern helps on changes of harmony. The 50% copy weight was fixed. The metrical rate, long continuation, extra octave, fan, circle, overhang and choice to launch the gesture are engineering choices. The printed sources give strongest support to four attacks per quarter.
* [Crossing the bar](seams/README.md). Among 5,241 measured bass changes at a bar, 137 include a quick repeat, 84 outside paired chord attacks, 11 a strict neighbor. These overlapping counts describe whole textures. Their hand and voice assignments are uncertain. The player uses fixed offsets for the optional crossings.
* [Longer touch history](learn/README.md) and [independent comparison](transfer/README.md). Signed byte inference matched the tested draws. The long fit lost on a held subset with room to play, so it stays outside the player.
* [Cadence diagnostics](arrival/README.md) and [one support repair](support/README.md). A missing pitch at one instant often represents an active upper line. One stationary support could safely enter earlier. [Dance behavior](behavior/README.md) still lacks a reliable title effect and the [sample audit](samples/README.md) found no new matching recordings for the target keys.

## One performance path

[Selection and verification](perform54.py) run inside reader.chains. The reader first solves the ordinary score. Before commitment, the same slot solver can replace the texture with a [moving pattern](flow54.py), [cross a bar](change54.py), [connect two held grips](link54.py), or [extend the final arrival](ending54.py). The solver checks key resets, finger motion, literal harmonies and the hand exported to the next call. A declined proposal retains the prior reading. The timed spread keeps explicitly resolving and already-held keys fixed. Earlier playing, lower hand and the tempo map remain exact on accepted ending-only changes.

Automatic rolling offers on harpsichord occupy 18% of the first draw and standalone links a separate 8%, before eligibility and hand checks. This is one potential passage per reading. Long rolls may change the later clock, bass releases and upper decisions. Stream previews cannot supply a final chord or the other half of a crossing. These choices are internal experiments. [Browser checks](worker.json) and [live Play](live.json) verify delivery, with no listener rating.

## Reproduce

From the repository root, use the existing R053 archive and authorized local inputs. See the [rhythm study](rhythm/README.md) for the four extraction and fit commands. Run the [terminal study](terminal/README.md), then the closing fit. The byte experiment is optional.

~~~sh
D=pretrain/round054
Y=.venv/bin/python
$Y -IB "$D/close/train.py"
$Y -IB "$D/learn/fit.py"
P=$($Y -IB "$D/build.py")
$Y -IB "$D/auditions.py" "$P"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8803 --player "$P" --takes local/round054/links.json
~~~

With 8802 and 8803 running, use another shell. The [delivered-seed](accepted/README.md), [397-case](regression/README.md) and [318-call](trials/README.md) reports include reproduction commands. Keep the local regression captures for R055.

~~~sh
D=pretrain/round054
node "$D/worker.mjs" 8803 "$D"
node "$D/routes.mjs" 8803
node "$D/live.mjs" 8803
node "$D/route.mjs" 8803 "$D"
node "$D/excerpts.mjs" 8803
node --input-type=module -e 'await import("./dev/check-figures.mjs");process.exit(process.exitCode||0)' figures 8803 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
