# R044 · From the half cadence into the tonic

[Open the player](http://127.0.0.1:8793/labs/continuonet/) · [29.51-second recording](../../local/round044/continuonet-endings.wav) · [Plan](PLAN.md) · [Verification](receipt.json)

**Keep the seventh through the bass change, then let the leading tone reach the tonic in the same voice.** On the 96 requests that exposed the problem, R044 kept all 240 seventh joins and restored all six displaced or missing motions. The [earlier panel](cross.json) still has six unresolved performances. This is a development checkpoint for the same reader and site worker. It uses the existing trained weights.

## Listen

The first performance in each pair is R043. The second is R044. Listen to the highest part on the final two bass notes. The recording includes the approach over the preceding bass. Each full performance uses the same written input and seed as its partner. The pulses, registration and lower fingers match within these three pairs. The upper parts can change on the way in. An organ pipe can continue sounding after a finger releases.

| Start of each half | New tonic | Full performances | What to follow |
|---|---|---|---|
| 0 and 4.38 s | 5.95 s | [Harpsichord](http://127.0.0.1:8793/listen/plain-r044-d-major-third) · [With C♯5–D5](http://127.0.0.1:8793/listen/return-r044-d-major-third) | Over B♭, G4–A4–D5 leads to E4–A4–C♯5 on A. A4 stays down. C♯5 releases as D5 enters on the D bass. |
| 9.13 and 14.36 s | 16.29 s | [Harpsichord](http://127.0.0.1:8793/listen/plain-r044-a-major-third) · [With G♯4–A4](http://127.0.0.1:8793/listen/return-r044-a-major-third) | G♯4 reaches A4 on the third pass. |
| 19.96 and 24.90 s | 26.72 s | [Organ](http://127.0.0.1:8793/listen/plain-r044-a-organ) · [With G♯4–A4](http://127.0.0.1:8793/listen/return-r044-a-organ) | In the full version, follow the same motion at both returns and again at the ending. |

All three [new worker results](worker.json) matched native MIDI. The [six Play checks](route.json) followed the staff, instrument and scheduled notes through the final tonic. The [sampler](../round043/excerpts.mjs) renders from the beginning, cuts matching windows at equal gain and verifies [different waveforms](excerpts.json) during the arrivals. These are selected comparisons. They do not establish listener preference or prove that the final two attacks alone caused the difference. The [224 saved links](routes.json) retain the earlier comparisons. All 36 choices in the three ordinary figure drawers passed the [Play test](../../dev/check-figures.mjs).

## What changed

The ordinary call still makes the first draft. If [reserving a seventh](../round043/README.md) repairs the half cadence but loses a physically marked motion out of V or v, [the reader](build.py) reopens that proposal before playback. [The backward search](back44.py) fixes the original dominant and the chord after it. It works back one chord from the dominant's exact pitches. Over A♭ going to G this leaves G still, takes B or B♭ back to C and D back to F. A natural or flat third belongs to the local arrival. A C minor primary tonus can admit either.

The new grip and every incoming and outgoing move must already be in the hand graph. The counterpoint check protects previous obligations. The candidate must meet the seventh tests, retain the marked role, rank and register, and physically release and strike the two keys at the seam. No earlier commitment can be rewritten. With every retry exhausted the ordinary player exposes the uncorrected draft as unresolved. A continuation cannot certify it.

## Tests and musical costs

* [Replay of the R043 panel](transfer/README.md) covers 12 bass lines and 96 requests. Four readings changed. They regain three ending motions and three turnarounds. The original 116 now all sound, including 100 out of retained joins. Three of the four retain the full pulse and lower assignments. Case 72 changes both. The net upper attack count falls from 10,816 to 10,808. All 87 complete R042 performances remain exact. Case 59 still lacks one upper pitch at the one-fifth probe of the last tonic.
* [Simultaneous support](support/EXPOSURE.md) reaches 80 ms on both sides with the actual crossing key in 215 of 240 joins, unchanged in total with one gain and one loss. At 92/28 the opening grip sounds for 115 ms, then E4 lifts for 620 ms before returning to span the bass change. At 72/8 D4 supplies the class of D5. The 80 ms threshold is a diagnostic. It has no status as a listening judgment.
* [Earlier lines](cross.json) compare the 128 R040 requests to R041 and the 288 R042 requests to R043. The former improve from 295 to 308 correct joins out of 320, and from 111 to 122 complete performances. All 111 earlier successes keep their MIDI. Cases 10, 14, 41, 44, 47 and 77 still have 12 missed joins. The latter keep 192 of 192, with six changed performances.
* [Guard tests](guard/README.md) include cancellation, evidence edits, forced refusal, transported fingers, the R042 eight- and sixteen-position examples and 25133. Strict historical replay matched 49 of 51. At 420113 and 420130 the rejected proposals were exactly the saved R043 readings. The replacements recover earlier motions while retaining timing and lower fingers. [Prior delivered seeds](accepted.json) and [397 regression calls](checks.json) passed. Historical retry selection remains a separate test.
* [Eight fresh lines](unseen/README.md) were fixed after sealing R044. Across 32 ordinary requests, R042 to R044 went from 66 to 80 correct joins out of 80. All 34 original motions survived and 70 joins reached 80 ms. The 26 previously complete performances stayed identical. The six changed performances came from two lines. They lost a net 82 upper attacks and only two kept the entire clock and lower hand.

## Which change helped?

After locking the fresh results, we ran [R043 on the six replacements](unseen/posthoc.json). Its seventh search already fixed the 14 missed joins. It lost seven of the ten earlier motions in those performances. [Direct replays](directions.json) confirm that on four requests R044 discarded precisely those R043 proposals before playback. On two C minor readings it restored B4–C5 at both returns. In D minor it recovered C♯5–D5 at a return and C♯4–D4 at the ending. With a **minor local arrival** the restored inner voice instead falls E4–D4. All seven match their original roles and pitches.

The backward step alone added two upper attacks across the six, from 824 to 826. Most of the thinning occurred in the preceding reservation. Keep R044 as a reversible development checkpoint. The next musical judgment is whether a clear cadence justifies that thinning, especially when the earlier figure could remain under the moving hand. There is no listener vote or production promotion here.

## Reproduce

Use the [R043 setup](../round043/README.md#reproduce), its local ledgers, the R041 transfer capture and the R043 transfer pair. The [guard](guard/README.md), [replay](transfer/README.md), [support](support/README.md), [exposure](support/EXPOSURE.md) and [fresh tests](unseen/README.md) give their own commands. Run those before the last receipt check.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round044
py=.venv/bin/python
"$py" -IB "$D/trial.py" local/round043/player-5e8929a885f9
player=$("$py" -IB "$D/build.py")
"$py" -IB "$D/cross.py" "$player"
# After running the fresh panel and its separate R043 comparison
"$py" -IB "$D/directions.py" "$player"
"$py" -IB pretrain/round043/regression.py "$player"
"$py" -IB "$D/accepted.py" "$player"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8793 --player "$player" --takes local/round044/links.json
~~~

In a second shell run

~~~sh
D=pretrain/round044
node pretrain/round028/worker.mjs 8793 "$D"
node "$D/routes.mjs" 8793
node pretrain/round043/excerpts.mjs 8793 round044
node pretrain/round030/listen/route.mjs 8793 "$D"
node dev/check-figures.mjs 8793 8765
.venv/bin/python -IB pretrain/round043/receipt.py local/round044/player-c54b40fc27ad
~~~
