# ContinuoNet R047 · Keep the upper hand when the bass turns

[Play R047](http://127.0.0.1:8796/labs/continuonet/) · [Earlier player](../round046/README.md) · [Plan](PLAN.md) · [Verified build](receipt.json)

**A request for a lower pincé now changes one bass note or leaves the reading alone.** Asking for the lower neighbor used to disable the ordinary cadence and memory planning. The right hand could lose a held seventh even when the bass declined to ornament. R047 plans the ordinary score first, fits the turn around that hand and rechecks what the next segment will receive. Spontaneous bass ornaments remain off. There is no change to the public site or the ordinary controls.

## Listen

In the [15.63-second comparison](../../local/round047/continuonet-bass-turns.wav), each figure plays plain first, then with one bass turn. The time in the first column is the next bass attack in the ornamented excerpt. Listen particularly for the difference between the two D–C–D figures. The following A enters after a long release. The B♭ in the second pair follows the returned D much more closely. Can you still follow that B♭ into the half cadence? The last pair has the most residual sound relative to the following bass in the 66 measured comparisons.

| Next bass | Figure | Plain reading | With turn |
|---:|---|---|---|
| 3.81 s | D3–C3–D3, then A2 | [Seed 39127](http://127.0.0.1:8796/listen/source-r047-sustain) | [1–2–1, longer gap](http://127.0.0.1:8796/listen/return-r047-sustain) |
| 7.61 s | D3–C3–D3, then B♭2 | [Seed 39127](http://127.0.0.1:8796/listen/source-r047-approach) | [1–2–1, into the approach](http://127.0.0.1:8796/listen/return-r047-approach) |
| 11.42 s | C3–B2–C3, then D3 | [Seed 28001](http://127.0.0.1:8796/listen/source-r047-recovered) | [2–3–2, previously refused](http://127.0.0.1:8796/listen/return-r047-recovered) |
| 15.08 s | D3–C♯3–D3, then E3 | [Seed 35072](http://127.0.0.1:8796/listen/source-r047-short) | [2–3–2, short gap](http://127.0.0.1:8796/listen/return-r047-short) |

The full readings start the figure at 2.525, 10.081, 13.255 and 5.872 seconds respectively. They use the site worker's notes and [the native fingering record](takes.json) and the original saved-take player. The [rendered windows](excerpts.json) verify a difference during the turn and at the next attack. All four are selected examples. No human judgment is implied.

## What changed in the model

The [public call comparison](contact/README.md) traced the problem to treating an ordinary bass request as an independent study. On 67 selected sites only 12 requests isolated the lower turn. Even the ten refused requests changed other notes. A test on the same ordinary plans with the existing finger model isolated 66 turns and preserved one plain reading.

The [new ordering](bass47.py) removes the gesture instruction while the same reader chooses the hand, plans the cadence and evaluates earlier history. It then considers one requested lower step and return on the uncommitted performance. The original main finger returns. The other hand, unrelated fingers and the outer dates must stay fixed. The retained movement, pulse, outstanding resolutions and observed upper history are checked again on the actual projected schedule. A failed final check restores the complete plain reading. Earlier mixed studies retain their own behavior. The [build](build.py) changes the reader, its version check and the ordering helper. The hand and memory weights remain those of R046.

| [Fresh harpsichord requests](transfer/README.md) | R046 | R047 |
|---|---:|---:|
| Requested | 40 | 40 |
| Played turns | 3 | 3 |
| Played turns changing only the intended figure | 0 | 3 |
| Refusals preserving ordinary MIDI and fingers | 8 / 37 | 37 / 37 |
| Complete retained-seventh joins | 14 / 64 | 64 / 64 |
| Original outgoing directions | 17 / 22 | 22 / 22 |
| Original gesture destinations | 172 / 212 | 212 / 212 |

The fresh panel contains ten new bass patterns. The three accepted sites come from two patterns. In the paired C minor jobs R046 ornamented only the major arrival’s lead-in and R047 only the minor one. Both kept the requested quality in the score. The other two accept the same position in A minor. All eight tonic requests declined. The 42 plain references were unchanged. Ten protected-site controls and two organ controls all declined cleanly. Only 53 of 64 complete joins have at least 80 ms of simultaneous support on each side, the same as the plain player.

* [Earlier sites](replay/README.md) cover 39 ordinary inputs and 67 requests, repeated with empty continuation. All 212 public calls matched their targets. Sixty-six turns isolated the three intended strikes. One crowding refusal preserved the original. All 106 projected readings reproduced the MIDI and fingers.
* [Streaming checks](guard/README.md) include 15 cuts and projections. Six turns survived, nine refusals kept the plain token, and three returns kept a 48 ms breath. The tests include changed evidence, cancellation, nested requests and removal of a note at final confirmation.
* [Worker](worker.json), [score and sampler](route.json) and [routing](routes.json) checks cover all eight new takes. All 250 links resolve. All 36 figure choices passed Play. [397 regression readings](checks.json) and [405 delivered-seed replays](accepted.json) passed. The live service is local only.

## What the training evidence supports

The [written bass audit](bass/README.md) left two space-compatible signs in one arrangement. The 384 archived performances added final octaves and no turns in the left hand. Those examples cannot teach when a performer would choose to embellish.

We could train a different question on actual sound. The [66 rendered pairs](acoustic/README.md) isolate the contribution of the next bass and how much sound differs after an ornament. The [timing predictor](predict/README.md) used the returned note's duration and the gap to the next bass. Its mean absolute error on withheld patterns was 2.13 dB against 3.63 dB for the mean. Adding pitch worsened held error to 2.74 dB. The [independent comparison](acoustic/forecast.json) on two further patterns measured 1.46 dB error for timing. This is a research estimate of signal level. It neither decides musical clarity nor controls the released or local player.

[The organ coverage study](coverage/README.md) addresses an independent refused R046 request. Advancing a required F5 by 39.6 ms and keeping the earlier clock and octave let the planner meet all three written sevenths. It also changed other right-hand assignments. This single exposed repair is excluded from R047.

## Reproduce

Use the [R046 build](../round046/README.md#reproduce), its listening links and the older R040 draft inventory. Generate the [reference pairs](contact/README.md), [replays](replay/README.md), [new lines](transfer/README.md), [stream checks](guard/README.md), [signal study](acoustic/README.md) and [predictor](predict/README.md) with their own recorded inputs. The latter studies are outside the player. For the saved examples use the original signal report and paired local takes.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round047
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB pretrain/round043/regression.py "$player"
"$py" -IB "$D/accepted.py" "$player"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8796 --player "$player" --takes local/round047/links.json
~~~

In a second shell use the local reference on port 8765.

~~~sh
D=pretrain/round047
node pretrain/round028/worker.mjs 8796 "$D"
node "$D/routes.mjs" 8796
node "$D/excerpts.mjs" 8796
node pretrain/round030/listen/route.mjs 8796 "$D"
node dev/check-figures.mjs 8796 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
