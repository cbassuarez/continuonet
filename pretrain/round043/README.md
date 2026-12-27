# R043 · Plan the held seventh before the first attack

[Player](http://127.0.0.1:8792/labs/continuonet/) · [33.65-second recording](../../local/round043/continuonet-sevenths.wav) · [Plan](PLAN.md) · [Verification](receipt.json)

**A successful half cadence can cost the ending.** Reserving a finger for the seventh corrected all 13 misses on the [new panel](transfer/README.md). The hand lost three leading tones at the final tonic and changed three other motions. [R044](../round044/README.md) investigates those losses. These R043 links retain the original comparisons.

## Listen

Each pair in the recording plays R042 then R043, with the complete preceding sound rendered before the cut. Both performances have the same pulse, registration, bass attacks and lower fingering. The upper hands can differ before the cadence. Listen for a note that stays in place as the bass drops a semitone. The times mark the new arrival in the recording. Use the two links on each line for the uncut performances.

| Time | Earlier and replanned | What changed |
|---|---|---|
| 6.10 s | [Organ](http://127.0.0.1:8792/listen/plain-r043-g-organ) · [Held G](http://127.0.0.1:8792/listen/return-r043-g-organ) | Over A♭, G3–C4–F4 becomes G3–B♭3–D4 on the G bass. Before, G moved to the top. |
| 14.35 s | [Harpsichord](http://127.0.0.1:8792/listen/plain-r043-a-keys) · [Held A](http://127.0.0.1:8792/listen/return-r043-a-keys) | A4 stays while C♯ sounds an octave lower over A. |
| 23.06 s | [Harpsichord](http://127.0.0.1:8792/listen/plain-r043-g-keys) · [Held G](http://127.0.0.1:8792/listen/return-r043-g-keys) | G5 stays above the descending parts, with B♭ below D. |
| 31.51 s | [Organ](http://127.0.0.1:8792/listen/plain-r043-a-organ) · [Held A](http://127.0.0.1:8792/listen/return-r043-a-organ) | D4 and G4 descend under a sustained A4. |

The [native takes](takes.json), [worker](worker.json), [notation and playback](route.json) and [sample windows](excerpts.json) cover four live requests and both sides of all four saved comparisons. R044 subsequently changed the two A examples to recover resolutions out of the dominant.

## How the player plans a complete score

The [reader change](build.py) classifies an ordinary complete call before any special instruction can be removed. A fresh score and the same score requesting a first hand record have the same access to preparation and the same seventh search. The reader tries the ordinary path first. A failed physical join on an identified approach can reopen the plan while every key is still unplayed.

First reserve the finger, then try removing the arrival ornament, then the approaching ornament. Try these alternatives with the original clock and lower assignments before admitting a freer replan. The [comparison](rehearse43.py) protects the score, local destination, quality, registration and seed. A complete search can alter the first chord. The player cannot spend this freedom on earlier audio, a projected hand or an explicit comparison. Exhaustion leaves a standalone draft marked unresolved. A request for a hand record then declines.

The [288 prior requests](compare.json) contain 192 seventh joins. The 19 misses across 12 requests fell to zero. Eight repairs reserved the contact, three clarified the destination and one withdrew the approach ornament. Ten preserved timing and lower assignments. Only one kept all assignments beginning before the faulty approach. The net cost was 82 upper attacks. The other 276 performances kept their MIDI.

The 96 newly frozen requests cover 12 different bass designs. Correct joins rose from 227 to 240. All 87 previously correct complete readings remained identical. The nine replacements cost 44 upper attacks. Six preserved the clock and lower hand. The number of original marked motions retained fell from 116 to 110. Two different marks appeared. Counting only the marks in the replacement would miss the loss.

The [guard tests](guard/README.md) cover explicit studies, calls crossing a cut, prior memory examples, invalid inputs, cancellation and exhaustion. The [397 earlier calls](checks.json) passed. The [historical retry test](parity.json) still differs on one descending tetrachord where a previously needed retry is avoided. [Replaying the actual delivered seeds](accepted.json) matched. This is a planning change with the previous trained tensors.

## Reproduce

Start from [R042](../round042/README.md#reproduce), including its local ledgers. Run the separate [guard](guard/README.md) and [transfer](transfer/README.md) commands before making the receipt. The original retry test is expected to report the difference above.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round043
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB "$D/compare.py" local/round042/player-9dbbd899f0ff
"$py" -IB "$D/compare.py" "$player"
"$py" -IB "$D/compare.py" "$player" summary
"$py" -IB "$D/regression.py" "$player"
"$py" -IB pretrain/round025/parity/check.py "$player"
"$py" -IB pretrain/round034/accepted.py "$player" "$D"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/serve.py --whole --port 8792 --player "$player" --takes local/round043/links.json
~~~

In a second shell with the same variables, use the local browser installation described in [development](../../dev/README.md).

~~~sh
node pretrain/round028/worker.mjs 8792 "$D"
node "$D/routes.mjs" 8792
node "$D/excerpts.mjs" 8792
node pretrain/round030/listen/route.mjs 8792 "$D"
"$py" -IB "$D/receipt.py" "$player"
~~~
