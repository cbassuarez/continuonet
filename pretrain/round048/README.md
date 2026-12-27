# ContinuoNet R048 · One gesture on the same hand

[Open R048](http://127.0.0.1:8797/labs/continuonet/) · [Previous R047](http://127.0.0.1:8796/labs/continuonet/) · [Plan](PLAN.md) · [Checks](receipt.json)

An explicit upper stroke now inherits the ordinary realization. Asking for a gesture previously changed the hearing of the whole piece. Even switching the gesture off changed 19 of 44 exposed MIDI files and one additional finger. All 44 off requests and 205 declined requests now reproduce their original notes and fingers.

## Listen

[Seven pairs, 33.2 seconds](../../local/round048/continuonet-upper-strokes.wav). Each pair plays the ordinary reading followed by the requested stroke. The times locate the target bass in the second excerpt. All full performances use the same site player. The selected contrasts test what the hands actually did. They do not establish listener preference.

| Time | Ordinary | Gesture | Listen for |
|---:|---|---|---|
| 2.52 s | [30125](http://127.0.0.1:8797/listen/source-r048-rise) | [Held, ascending](http://127.0.0.1:8797/listen/return-r048-rise) | Finger 2 holds G4 while C5 then E5 arrive |
| 7.04 s | [30125](http://127.0.0.1:8797/listen/source-r048-fall) | [Held, descending](http://127.0.0.1:8797/listen/return-r048-fall) | E5 then C5 over the same G4 |
| 11.72 s | [30102](http://127.0.0.1:8797/listen/source-r048-crush) | [Crushed note](http://127.0.0.1:8797/listen/return-r048-crush) | E4 overlaps F4 for 42 ms |
| 16.55 s | [30102](http://127.0.0.1:8797/listen/source-r048-step) | [Passing note](http://127.0.0.1:8797/listen/return-r048-step) | E4 lifts before F4, then D4 returns |
| 21.38 s | [30102](http://127.0.0.1:8797/listen/source-r048-hands) | [Redistributed](http://127.0.0.1:8797/listen/return-r048-hands) | Left thumb takes A3 above D3, the right hand enters later |
| 26.90 s | [39127](http://127.0.0.1:8797/listen/source-r048-brush) | [Three sweeps](http://127.0.0.1:8797/listen/return-r048-brush) | D5, F5 and B♭5 up, down and up just before A♭–G in C minor |
| 31.64 s | [30119](http://127.0.0.1:8797/listen/source-r048-organ) | [Organ](http://127.0.0.1:8797/listen/return-r048-organ) | Two complete lifts between the sweeps |

The harpsichord sweeps begin 14.21 seconds into the full reading. The three D3 comparisons begin at 1.03 seconds. [Decoded contacts](takes.json) and [rendered differences](excerpts.json) show where the gesture changes the output. Hand identity is established by the fingering, since the sound alone cannot identify a thumb.

## How the reader behaves

Use `reader.chains(**cfg, stroke={'mode':'passing','event':1})` with zero-based bass positions. Without an index it tries each eligible site in order. The [build](build.py) uses the same ordinary planner and the same ordering step as the lower turn. [Validation](upper48.py) protects endings, cadences, active memory decisions, ties, the whole bass, every other finger and note release, including substitutions and the delivered schedule. It refreshes ongoing posture and the last sixteen observations from committed keys. The earlier planning log describes decisions before the request. A rejected gesture retains the original hand and token. The older named studies remain separate controls, including two reference redistributions that still refinger a different key.

* [44 ordinary readings](contact/README.md) gave 59 isolated gestures in 264 requests, up from 41 isolated on R047. There were 38 local activity changes. Two changed the cue of a previously unselected offer. Recomputing those offers left their choices unchanged.
* [Ten new figures](transfer/README.md) gave four played gestures in 64 active requests. Sixty declined, 12 off controls and 12 protected sites stayed unchanged. All 48 retained sevenths survived. Only 39 met the stronger simultaneous support measure, just as in the ordinary readings. No rising hold or redistribution played on this panel.
* [33 handoff comparisons](guard/README.md) include cuts, projections, tampering and cancellation. [Six earlier memory contrasts](returns.json) reproduced all 44 segment MIDI digests, pauses and outgoing hand tokens. The later change disappeared when the relevant old cue was hidden.
* [Timing training](roll/README.md) measured 283 fresh upward rolls from 107 positions in three works. R048 keeps the six previous editorial timings. The new timing law is evaluated separately.
* All 397 [regressions](checks.json), 405 [delivered seeds](accepted.json), 14 [worker requests](worker.json), 14 [display and scheduling tests](route.json), 264 links and 36 figure choices passed. No production change.

## Reproduce

Start with the [R047 archive and listening links](../round047/README.md#reproduce) and the R030 saved requests. Follow the contact, transfer, guard and timing reports above for their test inputs.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round048
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB pretrain/round043/regression.py "$player"
for test in accepted returns auditions; do "$py" -IB "$D/$test.py" "$player"; done
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8797 --player "$player" --takes local/round048/links.json
~~~

With the reference on port 8765, in another shell run the browser tests.

~~~sh
D=pretrain/round048
node pretrain/round028/worker.mjs 8797 "$D"
node "$D/routes.mjs" 8797
node "$D/excerpts.mjs" 8797
node pretrain/round030/listen/route.mjs 8797 "$D"
node dev/check-figures.mjs 8797 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
