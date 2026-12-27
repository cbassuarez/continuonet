# R041 · Remember which voice moved

[Play locally](http://127.0.0.1:8790/labs/continuonet/) · [Five short listening pairs](../../local/round041/continuonet-returns.wav) · [Plan](PLAN.md) · [Verification](receipt.json)

Listen first to the A♭–G cadence in C minor. The upper G stays down, C descends to B natural or B♭ and F descends to D. In the second half of each pair D goes up to E♭ and returns after the third has spoken. The third example gives the ornament to B♭ itself. The player keeps the choice of moving part and the rhythm inside the figure from its own first attempt.

[The earlier experiment](../round040/README.md) found two defects. Rounding a minimum duration to the nearest tick could make it fractionally too short. And the predictor for the next ornament sometimes attributed the one just played to the wrong part. **Both corrections are in the ordinary reader.** The production site and the released player are unchanged.

## Listen

The [39-second recording](../../local/round041/continuonet-returns.wav) plays the corrected plain arrival first, then the same passage with the gesture recovered. These are the times of the first principal lift in each decorated example. On the web, press Play to hear each complete realization.

| Recording | What changes | Plain | Recovered |
|---|---|---|---|
| 5.0 s | Harpsichord, A♭ to G major. Hear the D turn over B natural. | [Plain](http://127.0.0.1:8790/listen/plain-r040-g-major) | [Turn](http://127.0.0.1:8790/listen/return-r040-g-major) |
| 12.2 s | Same bass, seed and instrument. D turns over B♭. | [Plain](http://127.0.0.1:8790/listen/plain-r040-g-minor) | [Turn](http://127.0.0.1:8790/listen/return-r040-g-minor) |
| 21.2 s | Organ, G minor. Listen to B♭–C–B♭ above the held G. | [Plain](http://127.0.0.1:8790/listen/plain-r041-g-third) | [Moving third](http://127.0.0.1:8790/listen/return-r041-g-third) |
| 29.5 s | Harpsichord in A minor. The fifth of the E major chord rises two steps and comes back. | [Plain](http://127.0.0.1:8790/listen/plain-r041-e-major) | [Run](http://127.0.0.1:8790/listen/return-r041-e-major) |
| 37.6 s | Organ in D minor. A nine-note alternation starts on E an octave below the first plan. | [Plain](http://127.0.0.1:8790/listen/plain-r040-dm-trill) | [Alternation](http://127.0.0.1:8790/listen/return-r040-dm-trill) |

Two further complete comparisons are the [E minor organ return](http://127.0.0.1:8790/listen/return-r041-e-minor) against its [plain reading](http://127.0.0.1:8790/listen/plain-r041-e-minor), and the [inner F♯ over B major](http://127.0.0.1:8790/listen/return-r041-em-inner) against its [plain reading](http://127.0.0.1:8790/listen/plain-r041-em-inner). The full readings include surrounding chords and later timing decisions.

The [audio script](excerpts.mjs) uses the site's saved-take decoder, actual instrument samples and Web Audio keyboard. It renders the preceding playing for acoustic context, then extracts the approach and destination. It stops admitting notes at the next bass, caps continuing keys at that cut, allows the room to decay and fades the edges. Both sides have the same gain. The transferable saved-take codec resolves timing to 5 ms, so the sub-millisecond clock repair is checked on raw contacts. The short clips demonstrate the ornament. Three pairs retain R040 addresses whose MIDI agrees with R041. The [sampler tests](sound.json) and [window checks](excerpts.json) establish signal differences. Aesthetic preference remains open.

## What changed in the player

[Timing and integration](build.py) preserve both outer limits of the corrected press. The first lift follows both moving notes by at least 150 ms, and the last press lasts at least 100 ms. Converting each lower bound to ticks rounds up. The final check compares exact clock units. The [isolated clock comparison](../round040/clock/README.md) identified five affected performances across the two datasets. One internal group moved a tick later and four moved a tick earlier. No acceptance changed.

[Voice attribution](listen41.py) operates after the keys are down. It reconciles the actual right-hand attacks with the heard voice tracks. One held note, one fresh support and one stepwise moving part must account for the whole arrival. The predictor receives the observed role in the grip and the family of the complete figure. Previously it could isolate the last two notes as a grace or lose a figure with a long first principal. An ambiguous observation keeps the earlier safe reading. The verification digest now runs before MIDI encoding, so a corrupted empty tempo trajectory receives a normal verification error.

## Results and limits

The 512 requests below include correlated variants. They were already available for diagnosing the R040 repairs. **This is a regression test.** The [original R040 holdout verdict](../round040/transfer/README.md) remains separate.

| Requests | Recovered gestures compared with R039 | Extra attacks | Timing corrections since R040 | Corrected voice ranks | Corrected families |
|---|---:|---:|---:|---:|---:|
| [384 earlier requests](comparison.json) | 17 | 46 | 3 | 3 | 7 |
| [128 transfer replays](transfer/README.md) | 5 | 14 | 2 | 1 | 3 |

The corrected memory changed the next sign probabilities in seven of the seventeen earlier recoveries. In the [controlled tests](guard/README.md), a different rank could write the correct part to memory yet have identical next probabilities when the descriptors shared a context. **No later MIDI change was attributable to the memory correction alone.** The recovered gestures themselves are audible. This pass reuses the existing learned proposals and weights. It supplies no evidence for raising the ornament rate of half cadences generally.

All 128 transfer requests played, with 111 complete readings and 295 correct joins out of 320, unchanged from R039. Of the five recoveries, four came before a separate ending, one at a return and none on a terminal chord. Seventeen readings retain at least one cadence fault. The same register, clock, earlier attacks and fingers and complete left hand survive each recovery. Later timing relative to R039 moved by at most 19.242 ms in the transfer group.

The [worker](worker.json) regenerated the four new readings. The sealed archive serves all [202 listening links](routes.json). The [streaming check](continuity.json) retained all 5,223 contacts in 66 tests. Automatic recovery applies to whole readings before playback. Existing streamed commitments and explicitly requested studies retain their behavior. [Same-seed verification](accepted.json) retained all 185 direct and 220 bridge cases. The historical [retry difference](parity.json) remains at 71302 on the descending tetrachord.

## Reproduce

Start with the [R040 checks](../round040/README.md#reproduce), including the [clock comparison](../round040/clock/README.md#reproduce), and the local site checkout. Use the repository root and Python 3.14 environment.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round041
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/comparison.py"
.venv/bin/python -IB "$D/transfer/run41.py" "$player"
.venv/bin/python -IB "$D/transfer/check41.py" "$player"
.venv/bin/python -IB "$D/guard/check.py" "$player"
.venv/bin/python -IB "$D/continuity.py"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# Expect exit 1 for the historical retry.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round034/accepted.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8790 --player "$player" --takes local/round041/links.json
~~~

In another terminal run

~~~sh
D=pretrain/round041
node pretrain/round028/worker.mjs 8790 "$D"
node "$D/routes.mjs" 8790
node pretrain/round028/sound.mjs 8790 "$D"
node "$D/excerpts.mjs" 8790
.venv/bin/python -IB "$D/receipt.py" local/round041/player-724c04d7e33e
~~~
