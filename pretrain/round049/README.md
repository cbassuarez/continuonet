# ContinuoNet R049 · Timing a rising roll

[Open the player](http://127.0.0.1:8798/labs/continuonet/) · [Earlier stroke study](../round048/README.md) · [Plan](PLAN.md) · [Verification](receipt.json)

On a requested fresh harpsichord roll the player can vary the interval between each pair of fingers. The same first key, all the pitches, every release and the entire fingering stay fixed. A distribution learned from 283 performed rises improved the match to the timing of two held works. The evidence supports varying both the span and the interior rhythm. Modeling a specific dependence between the gaps showed no advantage.

## Listen

[Six pairs in 25 seconds](../../local/round049/continuonet-rising-rolls.wav). The second member of each pair uses a fitted draw. The first two pairs use the same D3 bass and the same upper A3, D4 and F4. Listen for the F4 arriving last. The next four examples move other parts of the roll. These examples were selected to expose differences. The times locate the bass in the second excerpt.

| Time | First take | Second take | Change relative to first |
|---:|---|---|---|
| 2.68 s | [Ordinary](http://127.0.0.1:8798/listen/source-r049-arc) | [30102](http://127.0.0.1:8798/listen/return-r049-arc) | Top key 118 ms later |
| 7.51 s | [Even](http://127.0.0.1:8798/listen/source-r049-late) | [30102](http://127.0.0.1:8798/listen/return-r049-late) | Middle nearly fixed, top 37 ms later |
| 11.45 s | [Even](http://127.0.0.1:8798/listen/source-r049-middle) | [30105](http://127.0.0.1:8798/listen/return-r049-middle) | Middle 30 ms later, top 33 ms later |
| 15.43 s | [Even](http://127.0.0.1:8798/listen/source-r049-early) | [30110](http://127.0.0.1:8798/listen/return-r049-early) | Middle 19 ms earlier, top 9 ms later |
| 20.22 s | [Even](http://127.0.0.1:8798/listen/source-r049-broad) | [30119](http://127.0.0.1:8798/listen/return-r049-broad) | Middle 18 ms later, top 43 ms later |
| 23.95 s | [Ordinary](http://127.0.0.1:8798/listen/source-r049-brief) | [30140](http://127.0.0.1:8798/listen/return-r049-brief) | Top 42 ms earlier |

The [worker](worker.json) reproduced all twelve readings. The [score and sampler](route.json) scheduled the correct notes. The [stereo recordings](excerpts.json) differ in each target window. No listener discrimination or preference has been established.

## What was learned

Use `reader.chains(**cfg, stroke={'mode':'rise','event':1})` with a zero-based index. Omit the index to find the first verified host. Mode `even` uses the R025 width of 125.261 ms split equally. [The learned timing](rise49.py) draws once for each seed and bass event. It uses the 12 weighted width and first-gap combinations in the [training study](../round048/roll/README.md). The heavier, unsuccessful point predictors are excluded from the archive. The reader requires a fresh grip with the lowest key entering first or simultaneously. It preserves the original lowest onset, all assignments, and enough joint sounding time. It recomputes the posture, emitted contacts and measured history at a handoff. Ordinary Play keeps its existing placement and timing. No claim about historical descents, held keys or a particular national school follows from this study.

**Playback changes the distribution.** In 48 previously used harpsichord readings on eight lines, 12 requested rises and nine even controls played. [Trying each cell across each reading](timing.json) produced 134 successes in 576 trials. Thirteen readings had at least one legal result. The largest width error was 0.50 ms. Six accepted all twelve cells, five at the same event as the even control. This screen holds a cell constant while looking for a playable position. The live request draws separately at each event.

[The second test](selection.json) evaluated 2,592 combinations across 18 candidate positions. It weighted each timing by the chance all earlier offers failed. Replaying the actual seed recovered the same selected event and gaps in all 48 readings, including refusals. The paired law yields 11.17 expected accepted readings per 48. Drawing the two measured gaps independently yields 10.71. The independent law makes 144 combinations possible. The checkpoint retains the 12 observed joint centers and their small measured range.

| Two-gap energy score in ms, lower is better | Work 004 | Work 005 |
|---|---:|---:|
| Nine matching events, even | 30.90 | 30.88 |
| Same nine, learned widths split equally | 26.36 | 26.52 |
| Same nine, learned width and split | 24.19 | 23.32 |
| Five events allowing every cell, even | 31.03 | 31.01 |
| Same five, every cell | 21.83 | 22.48 |
| After first legal selection, fitted pairs | 21.80 | 22.42 |
| After first legal selection, independently crossed gaps | 21.40 | 22.09 |

The equal split at the learned width is a distribution control only. The other arms use timings remeasured after the hand check. The scores compare distributions conditional on a realized rise and say nothing about where a musician should play one. Many realizations share material. One sampled roll may be farther from an individual performance than an even roll.

## How often it transferred

* On [16 fresh designs](transfer/README.md), four of 32 harpsichord calls accepted both timings. The remaining 28 and all six organ controls declined. All 38 ordinary readings were unchanged. All 38 retained seventh joins survived. Only 33 met 80 ms of simultaneous support on both sides. The largest difference between the two options was 32.53 ms. Both options must differ from the ordinary reading by at least 35 ms, which gives no guarantee about their difference from each other.
* [Cuts and projections](guard/README.md) tested 27 configurations per option. Eight played per option, including repeated controls. One fitted cell accounts for these successes. Maximum onset error was below 0.6 ms. The six old [eight and sixteen chord returns](returns.json) matched again.
* All 397 [regressions](checks.json), 405 [delivered seeds](accepted.json), 36 figure controls and 276 listening addresses passed. Production is unchanged.

Derived timing weights use ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), [dataset](https://hdl.handle.net/11234/1-5963), [CC BY-NC-SA 4.0](../../player/ACoRD-LICENSE.txt). The original recordings and pitch sequences are excluded.

## Reproduce

Start with [R048](../round048/README.md#reproduce), its fitted timing study, listening links and R030 inputs. Follow the linked guard and transfer procedures for their own tests.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round049
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB pretrain/round043/regression.py "$player"
for test in accepted returns sweep condition; do "$py" -IB "$D/$test.py" "$player"; done
"$py" -IB "$D/measure.py"
"$py" -IB "$D/selection.py"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8798 --player "$player" --takes local/round049/links.json
~~~

With the reference on port 8765, run in another shell.

~~~sh
D=pretrain/round049
node pretrain/round028/worker.mjs 8798 "$D"
node "$D/routes.mjs" 8798
node "$D/excerpts.mjs" 8798
node pretrain/round030/listen/route.mjs 8798 "$D"
node dev/check-figures.mjs 8798 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
