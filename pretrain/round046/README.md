# ContinuoNet R046 · Preparing the seventh a chord earlier

[Play R046](http://127.0.0.1:8795/labs/continuonet/) · [R045 and its finger model](../round045/README.md) · [Plan](PLAN.md) · [Checks](receipt.json)

**The player can now prepare a different inversion one chord before the half cadence.** A figure that runs into the following harmony can then aim for a key that will actually be there. On a short arrival the third can have its place in the hand from the start. The primary tonus and the written major or minor quality of the local fifth remain explicit. Both keyboards, ordinary Play and Python use the same reader. This is a local development build.

## Listen

The [31-second comparison](../../local/round046/continuonet-preparation.wav) plays R045, then R046 in each row. Each starts two bass positions before the arrival. Follow the upper voices through the descending semitone in the bass. The clocks and lower assignments match within each pair. Other upper notes can change before the join. This compares the preparation as well as the result.

| New arrival in the comparison | R045 | R046 | What to listen for |
|---:|---|---|---|
| 9.35 s | [D minor, harpsichord](http://127.0.0.1:8795/listen/plain-r046-major) | [B♭ to A major](http://127.0.0.1:8795/listen/return-r046-major) | The A4 now stays down. C♯5 replaces the doubled E at the early chord check. |
| 18.94 s | [D minor, organ](http://127.0.0.1:8795/listen/plain-r046-short-minor) | [B♭ to A minor](http://127.0.0.1:8795/listen/return-r046-short-minor) | A4 carries through the eighth-note arrival. C5 speaks with the new bass. |
| 28.43 s | [G minor, harpsichord](http://127.0.0.1:8795/listen/plain-r046-g-minor) | [E♭ to D major](http://127.0.0.1:8795/listen/return-r046-g-minor) | D4 stayed down in both. In the new reading F♯4 enters on the beat. |

The [full takes](takes.json) arrive at 8.30, 8.49 and 6.38 seconds respectively. They are previously observed problems, chosen to illustrate different repairs. The [sampler test](excerpts.json) measures a changed waveform during all three arrivals. In the organ example the early third is only 6.12 ms earlier. The change of attack on A and the surrounding preparation matter more to this comparison than that small shift alone. No listening preference has been collected.

## When the hand reconsiders

The [original investigation](../round045/obligations/README.md) found that an ornament could promise one register before the next inversion was known. The [new rule](lead/lead46.py) checks that the intended cadential direction still sounds on the same rank. Each gesture in the new plan that promises a destination needs that exact key, rank and attack. An unplayed gesture can make another choice. It can also withdraw.

The player tries the existing plans first. Only a fresh whole reading can try an extra group of preparations. A target learned during the failed search becomes available before the preceding gesture chooses a destination. If a parallel going into the 763 is the only obstacle, the player can invert the previous chord, keeping its pitch classes, viable incoming and outgoing movements and existing cadence obligations. It prefers common keys and then less movement. On a pinned 480-tick arrival with a held root, the third can be required at entry. The native planner still chooses the attacks and fingers. The [integration](lead/install.py) checks a restored turn again after the R045 hand model acts. It adds no new fitted weights.

[The isolated study](lead/README.md) records why the earlier search is deferred. [The independent checks](guard/README.md) include cancellation, corrupt evidence, a forced unsuccessful search, prior commitments, projections and explicit studies. The guard verifies exact historic behavior on those restricted calls, including existing refusals. Rehearsal cannot revise an already played passage.

## How often it helps

| Earlier inputs | Calls | R045 correct joins | R046 correct joins | Changed readings | Upper attacks, R045 → R046 |
|---|---:|---:|---:|---:|---:|
| R040 | 128 | 308 / 320 | 320 / 320 | 8 | 12,366 → 12,343 |
| R042 including controls | 288 | 192 / 192 | 192 / 192 | 2 | 32,466 → 32,473 |
| R043 | 96 | 240 / 240 | 240 / 240 | 1 | 10,826 → 10,815 |
| R044 | 32 | 80 / 80 | 80 / 80 | 0 | 3,396 → 3,396 |
| R045 | 96 | 233 / 240 | 240 / 240 | 3 | 8,377 → 8,371 |
| **Total** | **640** | **1,053 / 1,072** | **1,072 / 1,072** | **14** | **67,431 → 67,398** |

[The paired ledger](results.json) records 626 unchanged readings. Nine changed readings had missed joins and five others made a promise in the wrong rank. Thirteen accepted the new search. R043 case 72 found a valid alternative among the original choices under the stronger destination check. The 1,094 previously performed directions all survived. A symbolic tenorizans in R040 case 74 still lacks the destination attack at tick 23,040 in both versions. All 46 R045 hand-model turns survived. R040 case 47 now has one more, C5–B♭4–C5 with fingers 5–4–5.

**The price of the repairs matters.** The number of valid gesture destinations in the changed readings fell from 94 to 75, with five further invalid promises removed. The other voice parts can become plainer. Automatic omissions moved in R040 case 41 and were introduced at two positions in R043 case 72. Clocks and lower assignments changed in R040 case 120, R042 case 92 and R043 case 72. All lower pitches and attack ticks remained identical. The [contact comparison](support.json) lists the changed releases, fingers and clock values.

The [second physical check](support.py) replayed both versions of the 14 changed readings. It requires the designated voice and a literal sustained key, checks the local third one fifth into the arrival, measures the other two lines separately and checks actual bass attacks. Complete joins rose from 17 to 36 of 36. A stricter measurement asks how long the same held key, the other two required upper keys and the bass all sound together on each side. **Only 27 of 36 now reach 80 ms on both sides**, up from 15. Seven have no simultaneous interval on the approach, including the first harpsichord example above. A valid moving line can therefore still leave an indistinct harmony.

## Fresh inputs and limits

* [Ten new lines](transfer/README.md) gave 80 identical performances. Both readers satisfied all 200 joins, 420 rank and pitch promises and 79 marked motions. Only 175 joins reached the 80 ms criterion. No extra preparation ran. This panel tests preservation.
* [Eight further lines](challenge/README.md) deliberately reproduce the local harmonies associated with the earlier failures. They were frozen before replay. Of 32 requests, the number satisfying both joins and gesture destinations rose from 29 to 31. Both repairs were on harpsichord with a major local fifth. They preserved the clock, lower fingers and all physical directions. One previously valid gesture was withdrawn. The 29 previous successes were identical. Both players refused the same organ request for insufficient duration of a written F. That leaves 93 of 96 requested joins available, all 93 correct on R046. These results cannot predict the rate on arbitrary music.
* [Native regression](checks.json) covered 397 readings. [Delivered-seed replay](accepted.json) preserved 185 native and 220 adapter results. The [site worker](worker.json) regenerated the three new readings exactly. [Staff and sampler checks](route.json) played all six takes. All 36 figure choices passed through the original Play control. [All 242 routes](routes.json) include the earlier listening library. Nothing was published.

## Reproduce

Start with the [R045 archives and links](../round045/README.md#reproduce). The earlier panels, the independent [transfer](transfer/README.md#reproduction), [challenge](challenge/README.md#reproduce) and [guard](guard/README.md#reproduce-from-the-repository-root) supply the separate comparisons. Run their commands with the sealed players before creating the receipt. Local reports are kept outside the model.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round046
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB "$D/panel.py" local/round045/player-6dd3c984d187
"$py" -IB "$D/panel.py" "$player"
"$py" -IB "$D/panel.py" "$player" summary
"$py" -IB "$D/support.py" "$player"
"$py" -IB pretrain/round043/regression.py "$player"
"$py" -IB "$D/accepted.py" "$player"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8795 --player "$player" --takes local/round046/links.json
~~~

In a second shell run the following with the local reference on 8765.

~~~sh
D=pretrain/round046
node pretrain/round028/worker.mjs 8795 "$D"
node "$D/routes.mjs" 8795
node "$D/excerpts.mjs" 8795
node pretrain/round030/listen/route.mjs 8795 "$D"
node dev/check-figures.mjs 8795 8765
.venv/bin/python -IB pretrain/round045/receipt.py local/round046/player-6c38808a3485
~~~
