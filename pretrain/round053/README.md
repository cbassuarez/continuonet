# ContinuoNet R053 · Internal integration candidate

[Play locally](http://127.0.0.1:8802/labs/continuonet/) · [Listening repertoire](LISTEN.md) · [Candidate archive](../../local/round053/player-6dcb41c88097.zip) · [Plan](PLAN.md) · [Verification](receipt.json)

**A request to decorate the second arrival can no longer erase the first turn in the tested C-minor ground.** The reader prepares and plays the ordinary performance before considering an explicit answer. The browser and native player now carry identical histories on the two long-range listening trials.

This candidate is private. The production site, released archive and public controls remain unchanged. The original score editor and local diagnostics both use the same complete Python player in the worker. No new musical weights were fitted for R053.

## Listen

[Three cadence comparisons in 18.13 seconds](../../local/round053/continuonet-arrivals.wav) · [Two earlier strokes and their answers in 22.01 seconds](../../local/round053/voices/continuonet-played-returns.wav) · [Concealed roll comparison in 4.52 seconds](../../local/round052/review-AB.wav)

| Time in the cadence recording | What to follow | Complete performances |
|---|---|---|
| 3.32 s | Asking for the next arrival used to remove D5–E♭5–D5 on the first major G. Both players decline the later request. R053 keeps that first figure. | [Earlier decline](http://127.0.0.1:8802/listen/source-r053-preserved) · [Preserved turn](http://127.0.0.1:8802/listen/return-r053-preserved) |
| 9.41 s | At the second G minor, B♭4 moves up to C5 and returns. The first figure is unchanged. | [Ordinary](http://127.0.0.1:8802/listen/source-r053-return) · [Second arrival](http://127.0.0.1:8802/listen/return-r053-return) |
| 15.77 s | On the last G minor, B♭4 reaches down to A♭4 and back before C. | [Ordinary](http://127.0.0.1:8802/listen/source-r053-ending) · [Before the close](http://127.0.0.1:8802/listen/return-r053-ending) |

Seed 71103 uses A♭ in the bass with G4, C5, F5 above it. G4 stays down across the change to G in the bass. C5 goes to B4 or B♭4, and F5 goes to D5. Both qualities continue in C minor. The first pair compares versions, the other two compare the same R053 reader with and without one requested answer. [The full memory trials](voices/README.md) change only the first statement and let the player decide on the return. No listener preference has been recorded.

## What changed

The [R052 audit](cadence/README.md) found that an explicit answer skipped parts of preparation and ordinary ornamentation. Even a refusal could alter the music. The [new order](ordering.py) keeps preparation, recurrent choice, existing timing and automatic recovery in the reference. It certifies a three-note substitution around one moving finger against that reference. A streamed answer must survive the committed cut and refresh measured history. Preview notes cannot become memories.

| Same 28 C-minor positions | R052 | R053 |
|---|---:|---:|
| Correct written joins | 28 | 28 |
| Already active at the destination | 5 | 5 |
| Explicit requests played | 15 | 11 |
| Isolated additions | 7 | 11 |
| Declines changing the original | 4 | 0 |
| Requests changing any other position | 10 | 0 |

All four former successes that now decline targeted a position already occupied by ordinary activity. [The replay](answer/README.md) also covers six E-minor controls and 14 handoffs on both keyboards. Of the 11 clean additions, nine are on returns and two precede an ending. No terminal request played. This is evidence about which figures fit. It gives no historical basis for treating every half cadence more floridly than a tonic.

### Fresh material

[Eight new designs](fresh/README.md), two seeds and two keyboards produced 32 ordinary and 32 requested readings. All 48 written retained sevenths kept the exact common pitch at the change of bass. Four requests added an isolated turn, all on the fifth. All 28 declines retained the sound and fingering. Across the 24 supported first arrivals, 11 were already active, four accepted a new figure and nine remained plain.

Every one of the 64 ordinary arrivals had more than 80 ms of full simultaneous support. **At one fifth of the way into the arrival, only 54 of 64 had the complete grip.** Seven misses occurred on active retained-seventh returns and three on the rising iv–V control. One retained approach had just 47.9 ms of exact overlap. Two simple-sixth controls lacked the exact simultaneous approach. An embellished line can leave and regain a chord tone. These checks do not establish when a listener will hear the destination as settled.

### A portable history

In [R051](../round051/voices/README.md), the logarithm of one interval differed by one binary rounding step across Python and WebAssembly. That difference propagated through four hand digests. [R053](time53.py) uses a binary logarithm rounded to 36 fractional bits for the two continuous time observations. All eight cross-runtime hand records now agree exactly. Earlier valid hands remain readable. Regenerating a hand under the new representation changes its identifier.

* [Recurrent validation](clock.json) used 14,752 observations in 175 takes, scoring 5,712 training, 957 development and 1,917 test opportunities. Maximum absolute probability difference was below 3.24 × 10⁻¹³. Zero decisions crossed 0.5.
* On the [six earlier comparisons](returns.json) all 44 regenerated hand identifiers changed as expected. Every physical field, MIDI sequence, pause and cue-muted response agreed with R052. All [512 ordinary readings](replay.json) retained their expected MIDI, placement opportunities and six earlier memory effects, including the five R052 timing changes on those lines.
* The [site worker](worker.json) reproduced each of the six cadence takes. [Actual Play](live.json) from five edited scores and three continuous bass lines generated 14 jobs. [Replaying the submitted configurations](mirror.json) natively reproduced the delivered seeds, MIDI, note counts and open and closed hands. This includes the A-minor descending tetrachord through a requested last round. With multiple passes the page draws a fresh seed. Use a saved performance link for exact replay.
* The earlier 397 regression readings and 405 direct and adapter references passed. All 36 figure controls and 298 saved URLs passed. The [four full memory performances](voices/links.md) use additional direct links. Playback and signal checks are independent of human judgment.

## Scale and release status

The [scale audit](scale/README.md) counts 35,259 fitted slots, 1.57 times R008, including alternative representations. Every model asset from R052 is unchanged. Earlier capacity sweeps showed worse validation loss at larger widths. The 10× coefficient target remains unmet. Synthetic examples, repeated takes and transpositions are counted separately from independent works.

The local instrument has 100 sampled recordings. All 8,641 checked contacts were within range. Of 4,336 contacts using a neighboring primary sample, 1,229 were G4 or A4. Neither new samples nor extra copies of existing recordings were added. [Ordinary style separation](../round050/README.md), automatic left-hand placement and the timing of the complete early arrival remain open. The earlier full 3.12 study is available for listening. The current direct parity result covers the short diagnostic only.

The [complete archive](compression.json) includes the two additional dance source inventories and the existing notices. Lossless compression reduced it from 2,892,900 to 2,820,504 bytes. The [packaging audit](package/README.md) found that the old site build filter would omit 141 R052 files, including 68 Python modules. The local server verifies the complete archive. Public distribution remains unapproved. No site repository, production player, release tag or public asset was updated.

## Reproduce

Use the [local environment](../../dev/README.md) and sealed R052. Keep the R052 comparison running on 8801 and the release comparison on 8765. The [cadence](cadence/README.md), [arrival](answer/README.md), [fresh](fresh/README.md), [scale](scale/README.md) and [package](package/README.md) studies have their own checks.

~~~sh
D=pretrain/round053
Y=.venv/bin/python
p=$("$Y" -IB "$D/build.py")
for step in regression accepted returns clock auditions; do "$Y" -IB "$D/$step.py" "$p"; done
for k in 0 1; do "$Y" -IB "$D/replay.py" "$p" "$k"; done
"$Y" -IB "$D/replay.py"
node pretrain/round024/pack.mjs "$p"
node "$D/links.mjs" "$p"
"$Y" -B dev/check_server.py "$p"
"$Y" -B dev/serve.py --whole --port 8802 --player "$p" --takes local/round053/links.json
~~~

With the server running, follow the [two-stage listening instructions](voices/README.md) and run the browser checks from another terminal. Use the original site's dependencies.

~~~sh
D=pretrain/round053
p=local/round053/player-6dcb41c88097
node "$D/worker.mjs" 8802 "$D" 8801
node "$D/routes.mjs" 8802
node --input-type=module -e 'await import("./pretrain/round030/listen/route.mjs");process.exit(0)' route 8802 "$D"
node "$D/excerpts.mjs" 8802
node dev/check-figures.mjs 8802 8765
node "$D/live.mjs" 8802
.venv/bin/python -IB "$D/mirror.py" "$p"
.venv/bin/python -IB "$D/receipt.py"
~~~
