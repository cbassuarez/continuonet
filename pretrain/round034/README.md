# ContinuoNet R034 · Keeping the inner voice through a cadence

[Play R034](http://127.0.0.1:8783/labs/continuonet/) · [R033](http://127.0.0.1:8782/labs/continuonet/) · [Plan](PLAN.md) · [Verification](receipt.json)

**The player can sustain an inner voice through a closing ornament, or release and renew it when the hand needs room.** All twelve previously refused requests on two exercises now play. The 196 previously playable requests keep their exact MIDI and fingering. The release rule is active in the common reader. The title study from [R033](../round033/README.md) remains optional.

## Listen

The new examples play ordinary requests at the original seeds. On both, follow the last two bass notes of the second statement, about 17.7 seconds in. Each has a nine-attack closing figure followed by the tonic.

| Performance | What to follow |
|---|---|
| [Hold D5 under the turn](http://127.0.0.1:8783/listen/release-held-closing) | Seed 33006. The supporting D5 remains down for an additional 54 ms. The clock, fingering and every other note match the rejected proposal. |
| [Lift D5 and return](http://127.0.0.1:8783/listen/release-renewed-closing) | Seed 33007. The hand releases D5 and A5 together. For 146 ms all keys are up. D5 returns 175 ms after its release. The figure lands on the intended tonic. |

The two bass lines have different rhythms. These illustrate two solutions to the same problem. They are separate exercises. The gap describes the physical keys. Harpsichord samples continue to decay after release. The [contact study](contacts/README.md) describes the earlier rejected proposals, with every timing change. The browser's scheduled contacts are in [browser.json](browser.json).

The checkpoint also retains the complete listening repertoire. Try [A♭ to G major](http://127.0.0.1:8783/listen/ground-ordered-major-after), [A♭ to G minor](http://127.0.0.1:8783/listen/ground-ordered-minor-after), [3.12](http://127.0.0.1:8783/listen/study312), [left-hand turn](http://127.0.0.1:8783/listen/flank-major-pince), [alternating strokes](http://127.0.0.1:8783/listen/alternate), [eight-event history](http://127.0.0.1:8783/listen/history-eight-full) and [sixteen-event history](http://127.0.0.1:8783/listen/history-sixteen-full).

| Fixed-clock dance pair | What changes |
|---|---|
| [Sicilienne](http://127.0.0.1:8783/listen/fixed-dance-sicilienne) · [Gigue](http://127.0.0.1:8783/listen/fixed-dance-gigue) | At the opening, E comes with C or 375 ms later. A later upper attack over D shifts by 187.5 ms. |
| [Chaconne](http://127.0.0.1:8783/listen/fixed-dance-chaconne) · [Passacaille](http://127.0.0.1:8783/listen/fixed-dance-passacaille) | At 4.5 s, three upper keys arrive together or enter one at a time. This was a rare isolated change. |

R034 reproduced all [720 recognition requests](dance.json). In the [R033 study](../round033/recognize/README.md) the right hand distinguished sicilienne from gigue with 81.25% held classification accuracy on both clocks. Chaconne versus passacaille was at chance. The source studies also disagreed. Automatic title selection stays off. Use the native `upper="dance"` option with a supported style and meter for a new performance in that study. The saved links use the existing site codec. Regenerating after an edit uses ordinary settings.

## How the repair works

The [R033 traces](../round033/behavior/LIFTS.md) found two places where a finger repair could withdraw a promised note. A batch request for earlier releases could shorten a held key. A separate adjustment, intended to leave time for a difficult movement, could also cut the key early. The cadence validator then rejected the complete take.

[The release limits](commit34.py) use the attack tick and pitch to identify the actual key. The full search consults all retained rows. The local search respects the current row and the start of the current figure. Each terminal key must reach its announced end. Sustained support is required until its scheduled lift or the cadence boundary, whichever comes first. Every note of an accepted extension keeps its scheduled duration. The existing search can reconsider its preparation, including whether to enter with that key down. The final independent check still requires the exact extension, destination, direction, timing and surviving contacts. No score-specific exception, second player, changed model weights or UI choice is involved.

## Limits and checks

* The [ordinary replay](ordinary.json) covers 208 requests. The twelve recoveries use two distinct exercises with different meter and style settings. The new [stress panel](stress/README.md) covers another 288 requests, 21,800 contacts, 28 closing ornaments and five committed extensions. All matched R033, including finger assignments. Only one of those five extensions had an incoming upper support, so the fresh evidence for this exact constraint is limited.
* Across 96 written seventh opportunities the same key stayed down 86 times, with 39 of 48 major and 47 of 48 minor arrivals. All ten [remaining cases](stress/gaps.json) on the C♯ minor ground played G♯4 on both sides with a gap. Eight organ cases could physically join that key in an offline test. That alone would leave the voice leading and octave assignment unresolved. The two harpsichord merges failed grip or fingering checks. None of those diagnostic edits are in this player.
* The original [retry comparison](parity.json) reports one changed result. On the descending tetrachord, 71302 now succeeds, so the reader has no need to retry 71303. [Both browser workers](retry.json) produced the same complete answer when given 71303 explicitly. Replaying **each historically delivered seed** directly matched all 185 [native ledgers and MIDI files and 220 adapter responses](accepted.json). Three other initial harmony refusals from the old request set remain under their existing retry policy.
* [All 141 inherited takes](takes.json) keep their MIDI. Two new examples bring the total to 143. The [worker](worker.json) checks native results against fresh Pyodide performances. The [sampler check](sound.json) compares the controlled gestures through the actual browser instrument. These checks do not measure listener preference. The local lab leaves production unchanged.

## Reproduce

Use the existing Python 3.14 environment and cached runtime in the [local lab](../../dev/README.md). First reproduce [R033](../round033/README.md#reproduce), including its ordinary and recognition observations, and keep its 8782 server available for the cross-version check. Run the [contact replay](contacts/README.md#verification) and [fresh controls](stress/README.md#reproduce) after building R034.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round034
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/check.py" "$player"
.venv/bin/python -IB "$D/dance.py" "$player"
.venv/bin/python -IB "$D/auditions.py" "$player"
.venv/bin/python -IB "$D/add.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# This strict retry comparison returns 1 for the newly playable seed at index 129.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB "$D/accepted.py" "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8783 --player "$player" \
  --takes "local/round034/takes-$(basename "$player")/links.json"
~~~

In another terminal with the same variables, run the browser and receipt checks.

~~~sh
node pretrain/round033/play.mjs 8783 "$D"
node "$D/retry.mjs"
node dev/check.mjs 8783
node dev/check.mjs 8783 --plain
node dev/check-figures.mjs 8783
node dev/check-play.mjs 8783
node pretrain/round028/worker.mjs 8783 "$D"
node pretrain/round028/sound.mjs 8783 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~
