# R066 · Let a rising roll gather into a chord

[Ordinary instrument](http://127.0.0.1:8815/labs/continuonet/) · [Hearing the change](../../local/round066/continuonet-r066-accrue.wav) · [Performance study](release/README.md) · [Player test](hand/PLAN.md) · [Candidate](candidate.json)

Listen for the way a line fills out **between** attacks. In the [first figure](http://127.0.0.1:8815/listen/source-r066-ring) fingers 1, 2 and 3 enter over 203 ms and then stay down together for another 146 ms. The first two release together before the next movement.

## Listening

Each pair uses the original harpsichord sampler with its room and key releases. In the five comparisons below, R065 plays first, then R066. All attacks, registers, pitch choices, bass contacts and tempo events match. Only upper releases change. The controls use normal Play requests. The site can also regenerate them without stored notes.

| Short comparison | Second pass | First changed release in second pass | Full reading |
|---|---:|---:|---|
| [One key held 44 ms longer](../../local/round066/continuonet-r066-isolated.wav) | 2.33 s | 3.10 s | [Isolated](http://127.0.0.1:8815/listen/source-r066-isolated) |
| [First three keys ringing](../../local/round066/continuonet-r066-ring.wav) | 3.85 s | 4.08 s | [Open](http://127.0.0.1:8815/listen/source-r066-ring) |
| [Fifteen longer releases in the same run](../../local/round066/continuonet-r066-accrue.wav) | 5.11 s | 5.52 s | [Middle](http://127.0.0.1:8815/listen/source-r066-ring) |
| [A neighbor into the next bass](../../local/round066/continuonet-r066-crossing.wav) | 5.32 s | 6.02 s | [Crossing](http://127.0.0.1:8815/listen/source-r066-crossing) |
| [Returning attack](../../local/round066/continuonet-r066-repeat.wav) | 3.02 s | 3.19 s | [Repeat](http://127.0.0.1:8815/listen/source-r066-repeat) |

[Control](http://127.0.0.1:8815/listen/source-r066-control) · [A♭ to G major](http://127.0.0.1:8815/listen/source-r066-major) · [A♭ to G minor](http://127.0.0.1:8815/listen/source-r066-minor) · [Two thirds over G](../../local/round066/continuonet-r066-thirds.wav). Both G arrivals keep the common G. In both readings the continuous roll plays but the requested later spread on the final C declines. The final chord sounds plain.

## One reader

The same [hand solver](hand/hold66.py) handles normal Play and a directed roll. A phrase can pass a voice into the next figure, open the right hand together with the bass and let the fingers gather into a harmony at different moments. The recordings suggested listening for these distinctions. Neither entered any dataset or numerical comparison.

The [signed model](release/ring66.py) scores compact, single-key rising skips spanning under an octave. The planner screens for the following displacement, available resets and the last three attacks of a grip. A held finger can release earlier if necessary. The [builder](build.py) puts this decision after contour and contact planning and before keybed commitment. The voice, seventh-chord obligations and physical checks still apply.

The [first trial](hand/first/candidate.json) changed which keys the history model heard close to the beginning and end of a chord. It lost later prepared attacks in four calls across draws 1, 3 and 4. The [fourth draw](hand/first/draw4.json) also showed a change in how a moving part was read after an earlier release was shortened on the real keybed. The replacement protects the keys heard at 18%, 82% and 84% of the span, the existing measurements in trajectories, history and the exposed voice. It rechecks moving voices after actual fingering. If necessary it shortens the region of new holds. All actual releases still enter the ordinary history model.

## Performance checks

[Matched runs](hand/matched.json) · [Contact corruption tests](hand/integrity.json) · [Fingering exceptions](hand/handoff066.json) · [Free timing](clock066.json) · [Regression](regression.json) · [Browser](worker.json) · [Ordinary regeneration](fresh.json) · [Sampler](audio.json)

* 2,592 paired calls cover eight existing panels plus 240 new seeds. Five panels preselect a roll-favoring random draw. Counts describe these tests, not how often arbitrary input will roll. All 604 existing rolls, 548 endings and ten links survived. One additional roll on 20-654846 kept its promised high C, cadence and seventh support. Seven familiar warnings all resolve to a left thumb over the fifth finger on the bass.
* Of 593 changed calls, 585 differ only in releases. Seven also change later timing, four of those alter left contacts, and one newly admits a roll. The process changes 5,336 individual contact ends over 3,241 grips. The final player produces 47,945 moving attack groups and 680 joined notes. There are 162 crossings.
* Among 9,311 matched ordinary rises, 74 already had three keys down for at least 32 ms. Now 3,053 do. All 61 comparable falling overlaps survive among 8,079 falls. Directed runs go from 25 to 594 of 1,631 rises with all ten of 1,101 falling overlaps intact. The ordinary comparison excludes 97 unmatched figures.
* All 400 regression readings matched, 185 native and 220 adapter checks passed, and all seven browser cases matched across the two ways of requesting the delivered plan. Play, score drawing and scheduling ran with the original UI. The 409 stored links include earlier checkpoints. The sampler test uses the original full lead-in. Its first change detector ignores differences within eight 16-bit amplitude units to exclude rendering noise. These are delivery checks. Human preference is unscored.

## Replay

Use the existing local archives, performance library and site checkout. The training data remain under the [source terms](../../player/SOURCES.md). Run each capture in its own interpreter. Set single-thread numerical libraries when running captures in parallel.

~~~sh
D=pretrain/round066
L=local/round066
Y=.venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for f in contact66 gather66 fit66 evaluate66; do "$Y" -IB "$D/release/$f.py"; done
"$Y" -IB "$D/hand/inventory66.py"
"$Y" -IB "$D/build.py"
P="$L/$(jq -r .source "$D/candidate.json")"
"$Y" -IB "$D/hand/capture66.py" 065 draw5
for k in ordinary fresh new long draw1 draw2 draw3 draw4 draw5; do
  "$Y" -IB "$D/hand/capture66.py" 066 "$k"
done
"$Y" -IB "$D/hand/check66.py"
"$Y" -IB "$D/hand/matched66.py"
"$Y" -IB "$D/hand/integrity66.py"
for n in 065 066; do
  "$Y" -IB "$D/hand/handoff66.py" "$n"
  "$Y" -IB "$D/auditions.py" "$n"
done
"$Y" -IB "$D/clock.py" 066
"$Y" -IB "$D/accepted.py"
"$Y" -IB "$D/regression.py"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
"$Y" -B dev/check_server.py "$P"
"$Y" -B dev/serve.py --whole --port 8815 --player "$P" --takes "$L/links.json"
~~~

With the [parent](../round065/README.md) on 8814, run the following from another terminal. Browser sessions and audio hashes can vary between runs. Use `--check` for fresh results.

~~~sh
D=pretrain/round066
node "$D/audio.mjs" 8815
node "$D/worker.mjs" 8815 "$D" 8814
node "$D/routes.mjs" 8815
node "$D/fresh.mjs" 8815
node pretrain/round054/route.mjs 8815 "$D"
.venv/bin/python -IB "$D/verify.py" --check
~~~
