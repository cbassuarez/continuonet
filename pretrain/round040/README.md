# R040 · Restore the moving voice after a held seventh

[Corrected R041 player](../round041/README.md) · [Frozen R040 player](http://127.0.0.1:8789/labs/continuonet/) · [Method](PLAN.md) · [Decision before transfer](LOCK.md) · [Checks](receipt.json)

The first reading sometimes decorates a destination beautifully but lets go of the upper common tone, or supplies the wrong third. The repaired reading can hold that upper note, move both other voices correctly and lose the entire gesture. A player who knows which voice moved can try to keep it.

The [shared reader](build.py) now attempts one such recovery automatically. On the new bass lines five performances recovered movement, including a five-note run. Two missed a literal timing minimum by less than half a tick. **Use [R041](../round041/README.md) for the corrected clock and voice memory.** The original R040 measurements and saved performances remain here.

## Listen

The left link in each row plays [R039](../round039/README.md). The right plays R040 on the same written exercise, seed and instrument. Press Play and listen at the time of the first departure. Each compared arrival differs in one voice only. The complete readings include whatever follows the arrival.

| Moment | What to follow | R039 | R040 |
|---|---|---|---|
| 8.61 s | Organ in D minor. The lowest upper part plays four quick E–F alternations. | [Plain](http://127.0.0.1:8789/listen/plain-r040-dm-trill) | [Nine strikes](http://127.0.0.1:8789/listen/return-r040-dm-trill) |
| 3.96 s | Harpsichord in B minor. Two lower neighbors in the middle part. | [Plain](http://127.0.0.1:8789/listen/plain-r040-bm-turn) | [Five strikes](http://127.0.0.1:8789/listen/return-r040-bm-turn) |
| 6.11 s | A♭ to G in C minor. Listen for B natural while D moves to E♭ and back. | [G major](http://127.0.0.1:8789/listen/plain-r040-g-major) | [With neighbor](http://127.0.0.1:8789/listen/return-r040-g-major) |
| 6.07 s | Same bass with B♭. The fifth again takes the neighbor. | [G minor](http://127.0.0.1:8789/listen/plain-r040-g-minor) | [With neighbor](http://127.0.0.1:8789/listen/return-r040-g-minor) |
| 17.48 s | C minor on organ. This time B♭, the third, moves to C and back. | [Plain](http://127.0.0.1:8789/listen/plain-r040-g-third) | [Moving third](http://127.0.0.1:8789/listen/return-r040-g-third) |
| 23.91 s | A minor on harpsichord. A longer rise and return over E major. | [Plain](http://127.0.0.1:8789/listen/plain-r040-e-major) | [Five strikes](http://127.0.0.1:8789/listen/return-r040-e-major) |

The last two are the sub-tick misses. The [WebAssembly worker](worker.json) reproduced all six current readings from the raw requests. [Serial sampler renders](sound.json) establish a signal difference during each event. The [audition check](auditions.py) compares everything down to the next bass, so a change of timing in a later chord cannot explain the difference. Listener preference remains open.

## How the hand decides

The [rule](return40.py) reads the original performed strikes on one part. An upper third or fifth may leave by step and return. Its role and semitone path stay the same even when the corrected grip changes the octave. The upper root stays down. Both moving keys and the bass must establish the new sonority first. A terminal, active or explicitly suppressed position is left alone.

Keep the corrected principal's initial attack and final release. Prefer all intervening dates exactly. If necessary, move the internal lifts and attacks as a group. Keep note lengths and gaps inside the gesture. The earlier analysis of [175 authorized performances](phrasing/README.md) found 36 isolated settled returns, none with this precise held-root setup. That evidence did not warrant a timing fit. The clock constraints are editorial and the source line and rhythm come from the model's own earlier performance.

Reuse the original reservation and seed. Try at most two offers, with the least proportional timing displacement first. Submit each to the keyboard before checking collisions, movements and subsequent choices. Require adjacent fingers, the exact other moving contact, every earlier action and finger, the complete left hand, tempo, registration and directed cadences. The next notes may change their dates by at most 90 ms but retain pitch, order and function. Failed offers leave the ordinary reading alone. An explicit R038 study and a streamed continuation already have separate musical commitments and remain unchanged.

## Evidence

* [Earlier plans](intent/README.md) contained motion at 332 of 488 plain reserved nonterminal arrivals. The earlier placement constraints allowed 252. The stricter closed-contour and timing criteria left 67 proposals on 59 requests. Multiple proposals can belong to one position. [Holding every other contact and finger fixed](intent/FROZEN.md) allowed 30 of these with adjacent fingers.
* [Whole-player replay](replay.json) recovered 17 gestures on the 384 development requests. These comprised thirteen three-note figures, three five-note figures and one nine-note alternation. There were 46 new attacks. Six gestures kept exact internal dates. One moved an octave. Fourteen affected later timing. The other 367 preserved the ordinary notes and fingering.
* The [hearing comparison](hearing.py) ran all 67 proposals individually. Every successful one was also possible with the other keys frozen. The native choice changed the next prediction relative to the earlier plain reading in all 17. Feeding just the newer ornament predictor a plain observation while the same keys played changed its next activity distribution in 17 and its sign distribution in 12. **That isolated intervention changed no later MIDI.** The full voice tracker followed all 17 paths. The sign predictor attributed three to another voice. See [measurements](hearing.json).
* [New exercises](transfer/README.md) gave 5 recoveries across 3 of 16 designs, adding 14 attacks. Only 3 met the literal timing bounds. Four occurred before a written ending and one at a return. No terminal was changed. There were 105 reserved positions where earlier nonbasic activity had vanished. This recovers only a fraction of that activity. Whole readings with all written obligations met stayed at 111 of 128, with 295 of 320 correct joins. All 128 played. This supplies no general evidence of stronger decoration at a half cadence than at the tonic.
* The [rounding diagnosis](clock/README.md) separates quantization from playing choices. The [mutation and isolation checks](guard/README.md) include two previously unbound fields, now covered by verification. [Continuation](continuity.json) matched the R039 physical history on 66 calls. [Regression at the delivered seeds](accepted.json) passed 185 direct and 220 bridge responses. The [older retry difference](parity.json) remains at the descending tetrachord, where the reader succeeds one seed sooner.

## Reproduce

Use the R039 sealed archive, the [local captures](intent/REPLAY.md), [frozen comparison](intent/FROZEN.md), [performance measurements](phrasing/README.md) and both [transfer runs](transfer/README.md). Build R040 before running the comparisons that use it. Keep all capture files local. Run the [clock sensitivity](clock/README.md) after the ordinary and transfer results.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round040
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/replay.py"
.venv/bin/python -IB "$D/hearing.py"
.venv/bin/python -IB "$D/guard/guard.py" "$player"
.venv/bin/python -IB "$D/continuity.py"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# Expect exit 1 on the historical retry difference.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round034/accepted.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8789 --player "$player" --takes local/round040/links.json
~~~

In another terminal run

~~~sh
D=pretrain/round040
node pretrain/round028/worker.mjs 8789 "$D"
node "$D/routes.mjs" 8789
node pretrain/round028/sound.mjs 8789 "$D"
.venv/bin/python -IB "$D/receipt.py" local/round040/player-bde17aab1ec4
~~~
