# ContinuoNet R045 · A moving voice above a held key

[Play R045](http://127.0.0.1:8794/labs/continuonet/) · [Earlier player](http://127.0.0.1:8793/labs/continuonet/) · [Plan](PLAN.md) · [Transfer lock](LOCK.md) · [Checks](receipt.json)

**One voice can turn while another finger holds the seventh through the bass change.** In 96 new performances the player restored eight such figures, one in each of eight readings. The other 88 stayed identical. In each change a single key becomes three. The clock, register, bass, all other keys and their fingers are the same. The model chooses fingers for a figure the earlier draft already contained. It has no instruction to make every half cadence more florid.

## Listen

In the [47-second comparison](../../local/round045/continuonet-turns.wav) each pair plays R044 first and R045 second. Times below point to the principal lifting in the second excerpt. The full readings use the ordinary site player. The seed 451073 examples both make a local minor arrival on G with G in the bass. On the harpsichord, follow the B♭ moving up to C while G stays down. On the organ, follow D moving up to E♭. The two gestures occur on different statements.

| Time | Figure and fingers | Earlier | Revised |
|---:|---|---|---|
| 7.12 s | B♭4–C5–B♭4, 3–4–3 | [Harpsichord](http://127.0.0.1:8794/listen/plain-r045-transfer-harpsichord) | [Third](http://127.0.0.1:8794/listen/return-r045-transfer-harpsichord) |
| 16.29 s | D5–E♭5–D5, 3–4–3 | [Organ](http://127.0.0.1:8794/listen/plain-r045-transfer-organ) | [Fifth](http://127.0.0.1:8794/listen/return-r045-transfer-organ) |
| 21.84 s | E4–F4–E4, 1–2–1 | [Harpsichord](http://127.0.0.1:8794/listen/plain-r045-d-keys) | [Then E4 resolves to D4](http://127.0.0.1:8794/listen/return-r045-d-keys) |
| 28.83 s | C5–B♭4–C5, 4–3–4 | [Harpsichord](http://127.0.0.1:8794/listen/plain-r045-minor-third) | [Lower neighbor](http://127.0.0.1:8794/listen/return-r045-minor-third) |
| 36.48 s | C5–B♭4–C5, 4–3–5 | [Harpsichord](http://127.0.0.1:8794/listen/plain-r045-handoff) | [New finger on the return](http://127.0.0.1:8794/listen/return-r045-handoff) |
| 45.67 s | B♭4–C5–B♭4, 2–3–2 | [Organ](http://127.0.0.1:8794/listen/plain-r045-c-organ) | [Third](http://127.0.0.1:8794/listen/return-r045-c-organ) |

Only the first two pairs are from the new panel. [Exact timings](takes.json) refer to the full recordings. The [audio test](excerpts.json) uses the released keyboard samples, original clocks, a matching window and no per-take gain adjustment. Each comparison has a matching lead-in to the tolerance of the keyboard's release and a measurable difference during the figure. This verifies a signal difference. Musical preference remains open.

## What the model learned

An [earlier comparison](anatomy/README.md) located 72 of 82 missing upper attacks on the arrival itself. The original player guarded an entire harmony to keep one key down. [The new reader](turn45.py) examines the unplayed draft for three consecutive strikes in one voice. The step and return must fit the same third or fifth. It keeps both gaps and the auxiliary duration in ticks, shifting the interior together only as far as necessary, up to one quarter of the slot. It requires settled support for 150 ms and 100 ms back on the principal. It preserves a literal crossing key, the other sounding ranks, the outside attack and release and the outgoing resolution. Terminal V/v, requested omissions, retained hands and explicit studies keep the earlier behavior.

The [first replay](REPLAY.md) recovered just one turn in 59 development requests. Resampling the passage also disturbed other notes. In the local revision the reader instead locks the other contacts, fits the proposed hand and repeats voice, movement, clock, hearing, bass and cadence checks before the first commitment. The revised line enters the ordinary history. The following phrase keeps its planned notes. This version recovered 28 of the same 59. The [independent guard](guard/README.md) checks actual notes and verifies cancellation, bad evidence and failure recovery.

The [finger learner](learn/README.md) uses 2,903 verified synthetic examples. On six withheld bass shapes the surrounding fingers raised the first-choice score from 289 to 348 of 421. The [precision experiment](precision/README.md) reproduces the exported byte weights from the float fit. Eight-bit gradient feedback kept the same predictions. Jointly quantizing weights and gradients worsened loss on all six held groups. The [30 scaling fits](scale/README.md) favor expanding bass coverage before increasing width. The installed model has 3,422 parameters and uses byte weight storage with float inference.

## What reached the player

* [New panel](transfer/README.md) covers 12 lines, 96 readings and 240 joins. Moving arrivals rose from 32 to 40 and arrivals with a neighbor return from 25 to 33. Seven new figures are excerpts of longer lines. One restores the entire three-strike line. Six keep the interior dates exactly. All eight occur on previously correct joins, five within repetitions and three before a separate tonic finish. None occurs on the 19 joins repaired by R044.
* [Matched finger comparison](transfer-control.json) offers the same figures while changing the hand search. Keeping the original finger and its immediate neighbor admitted seven. Ranking the wider legal family by distance admitted eight. The trained ranker also admitted eight and changed two hand assignments relative to distance. The MIDI of those eight is identical under both full searches. The gain of one figure comes from expanding legal paths. Learning changed which hand performs it.
* All 95 marked directions survived. Both readers meet 233 of 240 native joins. Only 211 have at least 80 ms of full support on both sides. Seven failures remain across three performances. [An independent study of earlier misses](obligations/README.md) led to [R046](../round046/README.md).
* The [397 reader tests](checks.json) and [185 native and 220 adapter replays](accepted.json) passed with earlier delivered seeds. The [browser worker](worker.json) regenerated the six revised readings exactly. The [staff and keyboard](route.json) played all 12 and the [routes](routes.json) preserved the 224 earlier links. There is one reader, no site edit and no release.

## Reproduce

Use the local [R044 build](../round044/README.md#reproduce) and saved links, then the [training commands](learn/README.md#reproduce) or the checked weight file. The historical R040 draft archive is needed for extraction and the development screen. The first resampling code and its 59 observations are preserved locally under the pilot directory and its companion ledger. They are only needed to repeat the earlier comparison in control.py.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round045
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB "$D/screen.py" "$player"
"$py" -IB "$D/diagnose.py" "$player"
"$py" -IB "$D/control.py" "$player"
# Run the transfer commands in transfer/README.md before making the takes.
"$py" -IB "$D/control.py" "$player" transfer
"$py" -IB "$D/guard/check.py"
"$py" -IB pretrain/round043/regression.py "$player"
"$py" -IB "$D/accepted.py" "$player"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8794 --player "$player" --takes local/round045/links.json
~~~

In a second shell run the following.

~~~sh
D=pretrain/round045
node pretrain/round028/worker.mjs 8794 "$D"
node "$D/routes.mjs" 8794
node "$D/excerpts.mjs" 8794
node pretrain/round030/listen/route.mjs 8794 "$D"
.venv/bin/python -IB "$D/receipt.py" local/round045/player-6dd3c984d187
~~~
