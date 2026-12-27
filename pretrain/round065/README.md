# R065 · A chord inside a roll

[Play locally](http://127.0.0.1:8814/labs/continuonet/) · [Study of attack size](size/README.md) · [Finger and release checks](hand/strokes.json) · [Verification](verify.py)

The right hand can gather into two or three keys as a new bass note sounds, then leave the grip in motion. Both ordinary Play and a prompted gesture use the same reader. The two private listening references suggested questions. Neither is in the training, calibration or evaluation material. The production site is unchanged.

## Hear it

Each comparison plays R064 then R065 with the same seed. The block and dyad examples change only the additional key contacts. The other examples allow subsequent choices to respond. The [audio checks](audio.json) use the site's harpsichord, including the ringing notes from before the excerpt.

| Comparison | Second pass | New attack in the clip | Full performance |
|---|---:|---:|---|
| [B♭, E♭, G together](../../local/round065/continuonet-r065-block-entry.wav) | 3.02 s | 4.05 s | [To G major](http://127.0.0.1:8814/listen/source-r065-block) |
| [Two keys at the bass change](../../local/round065/continuonet-r065-dyad-entry.wav) | 2.71 s | 3.75 s | [Dyad](http://127.0.0.1:8814/listen/source-r065-dyad) |
| [A full chord and returns in pairs](../../local/round065/continuonet-r065-brush-entry.wav) | 4.93 s | 6.19 s | [Moving groups](http://127.0.0.1:8814/listen/source-r065-brush) |
| [A neighbor crosses before a new grip](../../local/round065/continuonet-r065-crossing-entry.wav) | 5.52 s | 9.16 s | [Crossing](http://127.0.0.1:8814/listen/source-r065-crossing) |
| [Pairs across the change](../../local/round065/continuonet-r065-gather-entry.wav) | 3.71 s | 4.63 s | [Over the bar](http://127.0.0.1:8814/listen/source-r065-gather) |

The first block uses fingers 1, 2 and 4, together for 102 ms at 5.211 s in the full take. Hear [G major and G minor over G](../../local/round065/continuonet-r065-thirds.wav) and the [minor version](http://127.0.0.1:8814/listen/source-r065-minor). Both keep the common G over A♭ into the G bass. The measured simultaneous support for each full harmony exceeds 1.9 seconds. The [unchanged control](http://127.0.0.1:8814/listen/source-r065-control) preserves the complete roll with a plain ending. Its proposed terminal spread declined in the parent too.

## What changed

* The signed-byte performance fit supplies a change in odds at a new bass. It improves held group-size forecasts on both test works. The decision between three and two keys is exploratory. Results after adaptation, musician exclusion and shorter attacks are mixed. The [entry rule](hand/entry65.py) leaves the prior grouping law in charge inside the chord. It preserves a protected answer at a bar crossing and uses only keys that leave the next moving finger clear.
* The [ordinary](hand/ordinary.json), [additional](hand/fresh.json), [new](hand/new.json), [directed](hand/long.json) and [four](hand/draw1.json) [disjoint](hand/draw2.json) [wave](hand/draw3.json) [draws](hand/draw4.json) cover 2,352 paired requests. They reuse 24 scores. All 526 rolls, 499 closing gestures, ten other links, registered hands, written bass attacks, prior targets and directed motions survive. Of 41,220 attack groups, 784 were eligible entries. The solver offered 43 triples. Eight were playable, 29 became dyads and six remained single. Including the 44 direct dyads gives 81 joined entries. Eighty arise on draws that the continuing stroke prior alone would have left single.
* MIDI changed in 78 performances. In 59 of those the entire lead, timing and left hand matched. There were 12 tempo map changes, three changes of attack ticks and eight changes in left-hand contact data. The seven old motion warnings have identical MIDI to the [verified left-thumb handoffs](../round064/move/handoff064.json). The first trial lost [one roll](hand/first/draw3.json) because of a promised pitch. The final hand reduced a grip in two cases and preserved the earlier MIDI in both. The subsequent [240 new seeds](hand/draw4.json) kept all 77 rolls. Of 126 eligible entries on that draw, one full chord and 12 dyads played.
* The [release study](hand/strokes.json) found that 18 of 81 added grips had at least 30 ms of clear air before them. All 81 overlapped the next strike. This limits the range of articulation. The repeated joined figures demonstrate a strumming effect. They are distinct from a fully lifted sequence of reversed sweeps.
* All seven [played plans](takes.json) replay with the same MIDI and fingers. The strict combined control request still declines when explicitly asking for the unavailable spread. Seven [worker](worker.json), [fresh Play](fresh.json) and [saved playback](route.json) cases agree with the native player or its scheduled events. All [402 links](routes.json) resolve here. There are 400 unchanged [regressions](regression.json), 185 native and 220 adapter [checks](accepted.json). The [clock](clock065.json) retains its previous meter and tempo separation. No listening preference is inferred.

## Reproduce

Use the existing research banks and R064 captures for the training and audit steps. Only the sealed player and local links are needed to listen. Use one thread for the numerical study.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round065
L=local/round065
P=$L/player-e5aaee348365
$Y -IB "$D/size/collect65.py" written
$Y -IB "$D/size/collect65.py" live
for f in fit65 evaluate65 transfer65
do
  $Y -IB "$D/size/$f.py"
done
$Y -IB "$D/build.py"
$Y -IB "$D/hand/capture65.py" 064 draw4
for g in ordinary fresh new long draw1 draw2 draw3 draw4
do
  $Y -IB "$D/hand/capture65.py" 065 "$g"
  $Y -IB "$D/hand/check65.py" "$g"
done
$Y -IB "$D/hand/strokes65.py"
$Y -IB "$D/hand/integrity65.py"
$Y -IB "$D/clock.py" 065
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/auditions.py" 064
$Y -IB "$D/auditions.py" 065
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8814 --player "$P" --takes "$L/links.json"
~~~

In another terminal with R064 on 8813, use the following commands. Pass `--check` when validating new measurements against the setup without issuing a new [receipt](receipt.json).

~~~sh
D=pretrain/round065
node "$D/worker.mjs" 8814 "$D" 8813
node "$D/routes.mjs" 8814
node "$D/fresh.mjs" 8814
node pretrain/round054/route.mjs 8814 "$D"
node "$D/audio.mjs" 8814
.venv/bin/python -IB "$D/verify.py" --check
~~~
