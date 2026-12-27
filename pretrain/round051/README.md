# R051 · When the whole ground returns

[Open the local player](http://127.0.0.1:8800/labs/continuonet/) · [Plan](PLAN.md) · [Draws and controls](results.json) · [Verification](receipt.json)

**The longer phrase changed six of 512 readings.** Every one of those changes disappeared when only four prior events remained available. All six survived silencing just the corresponding earlier activity flag. This is evidence of sensitivity to the phrase as a whole. It gives no general reason to imitate a specific earlier ornament.

## Listen

[Hear the earlier roll and the later answer](../../local/round051/voices/continuonet-played-returns.wav). In this [separate follow-up](voices/README.md), a played roll nine or ten bass entries earlier changes the order of the upper notes. The original corresponding-event test was negative. Four of 86 exploratory interventions on the same ground changed the answer, with three distinct contrasts. The [ablation study](performed/README.md) removes the effect by silencing the actual changed observation. The two runtimes agree on played schedules. One log duration rounds differently, affecting four hand digests.

[Three comparisons in 13.28 seconds](../../local/round051/continuonet-grounds.wav). R050 plays first in each pair. R051 follows on the same written line, instrument, seed and tempo map. The times below point to the second version of the contrasting figure in the short recording.

| When | Earlier | Current | What the right hand does |
|---|---|---|---|
| 2.58 s | [50102](http://127.0.0.1:8800/listen/source-r051-six) | [Six bass notes](http://127.0.0.1:8800/listen/return-r051-six) | Over E3 the harpsichord adds A5 before G5. The upper attacks are now C5, A5, G5, C6. |
| 7.24 s | [517622](http://127.0.0.1:8800/listen/source-r051-line11) | [Eleven](http://127.0.0.1:8800/listen/return-r051-line11) | A4, E5, E4 becomes A4, D5, E4, E5. The later E5 changes the shape of the figure. |
| 11.91 s | [517741](http://127.0.0.1:8800/listen/source-r051-line12) | [Twelve](http://127.0.0.1:8800/listen/return-r051-line12) | The organ replaces D4, C4, D4 with just E4, D4. |

The six-event example is an additional [diagnostic](hosts/README.md). The others come from the main screen. Later free notes can differ. The [worker](worker.json) repeated each request on its own archived player. The [ordinary page](route.json) scheduled the contacts and drew the score through each target. The [stereo windows](excerpts.json) use the site sampler, full acoustic lead-in and a shared gain. The measured signal changes establish where to listen. They give no listener preference.

## What the player knows

The [reader](build.py) keeps the R042 eight- and sixteen-event local match, including its previous priority and attempt budget. A local match can occur despite a later change in the score. For a **whole** return at five through fifteen events except eight, the [new comparison](ground51.py) checks every written position. It compares bass spelling and pitch, figures, local ordinal, harmony, meter, beat and duration. A committed stage carries the width only if a complete statement ends exactly at the cut. Replay compares all of the earlier statement before limiting recurrent activity to the latest sixteen observations. No performed preview enters that history.

The same 432 signed-byte coefficients score every uninterrupted prefix of eight to sixteen events. No trained coefficient changed. The older draw, clock, bass, earlier keys and fingers, registration, suspensions, cadences, approach to the close, and finish are protected. There is no new setting or UI path. A rest or split interrupts the measurement. On a return after an edit the old and new meanings of recurrence can differ.

## Results

| Events in each statement | Opportunities | Changed draws | Accepted readings |
|---:|---:|---:|---:|
| 5 | 0 | 0 | 0 |
| 6 | 32 | 1 | 0 |
| 7 | 38 | 4 | 0 |
| 9 | 23 | 3 | 0 |
| 10 | 42 | 0 | 0 |
| 11 | 87 | 14 | 3 |
| 12 | 134 | 18 | 3 |

Eight [written lines](panel.py), two keyboards and 32 seeds per keyboard all played. 225 calls offered 356 sites. After the first accepted change or two attempts, later switches were left alone. Eighteen attempts changed protected contacts, twelve lost the proposed choice, and two changed the score. Only one of six successful targets survived masking all activity earlier than the last four. None survived keeping timing alone.

* [Independent transfer](transfer/README.md) covered 18 different lines across both instruments in whole and streamed calls. One of 72 jobs changed sound. On the fifth bass of the twelve-event C minor return, G4 enters 61 ms earlier, before D4. No extra notes. All 48 required joins survived. The earlier cue affected this score calculation, but on that original first statement [every requested stroke at that cue](cue.json) declined.
* [Boundary checks](guard/README.md) cover a late edit, a carried stroke on the last kept chord, an interruption and an earlier eight-event effect. All 33 malformed boundary probes now fail on entry. A separate inherited type defect allows a deliberately rewritten Boolean index through two nonordinary paths. The next ordinary call rejects it.
* [Historical measurements](lag/README.md) show no exact six- or seven-event repeats in either held work. Longer measured context helps general prediction. A six- or seven-event echo remains an extrapolation.
* The previous six [controlled trials](returns.json), 397 regression readings, 405 delivered seeds, 36 figure controls and 286 listening links checked out. The 512-call grid also matched exactly after moving the new boundary check before the early exit for jobs without draws.

## Reproduce

Use the [local setup](../../dev/README.md) and sealed R050 parent. Keep R050 on 8799 and the released comparison on 8765 for the worker and figure checks. The transfer, lag, boundary and host studies have their own instructions.

~~~sh
D=pretrain/round051
L=local/round051
Y=.venv/bin/python
p=$("$Y" -IB "$D/build.py")
"$Y" -IB pretrain/round043/regression.py "$p"
"$Y" -IB "$D/accepted.py" "$p"
"$Y" -IB "$D/returns.py" "$p"
for i in 0 1 2; do "$Y" -IB "$D/study.py" "$p" "$i"; done
"$Y" -IB "$D/study.py"
"$Y" -IB "$D/cue.py" "$p"
"$Y" -IB "$D/auditions.py" "$p"
node pretrain/round024/pack.mjs "$p"
node "$D/links.mjs" "$p"
"$Y" -B dev/check_server.py "$p"
"$Y" -B dev/serve.py --whole --port 8800 --player "$p" --takes "$L/links.json"
~~~

With the server running in a separate terminal, use the original site's local dependencies.

~~~sh
D=pretrain/round051
node "$D/worker.mjs" 8800 "$D" 8799
node "$D/routes.mjs" 8800
node --input-type=module -e 'await import("./pretrain/round030/listen/route.mjs");process.exit(0)' route 8800 "$D"
node "$D/excerpts.mjs" 8800
node dev/check-figures.mjs 8800 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
