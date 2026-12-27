# ContinuoNet R050 · Does the dance name reach the hands?

[Open the local player](http://127.0.0.1:8799/labs/continuonet/) · [Timing study](../round049/README.md) · [Plan](PLAN.md) · [Verification](receipt.json)

**The genre reaches the reader now. It rarely changes what the hands play at matched settings.** With only the dance name changed, the primary search found two differences on one bass line in 80 sicilienne–gigue pairs. None of the 80 chaconne–passacaille pairs changed. These counts come from four designs with reused seeds. A separate panel of repeated grounds gave 32 identical pairs. They do not support a blind identification test.

## Listen

[Both pairs in 7.47 seconds](../../local/round050/continuonet-dance-placement.wav). Gigue comes first in each pair. Both readings have the same 6/8 score, 80 BPM setting, practice, amount and seed. They share the actual tempo map through the first contrasting event. Later tempo differences reach 11 ms in elapsed time.

| Seed | Gigue | Sicilienne | What changed |
|---|---|---|---|
| 50117 | [Opening chord](http://127.0.0.1:8799/listen/source-r050-start) | [High turn](http://127.0.0.1:8799/listen/return-r050-start) | At 1.63 s in the comparison, E5 moves through F5, E5 and D5 back to E5. The gigue also proposed an ornament. Its candidate failed the meter check. |
| 50115 | [Spread](http://127.0.0.1:8799/listen/source-r050-third) | [Lower turn](http://127.0.0.1:8799/listen/return-r050-third) | At 6.17 s in the comparison, A3 moves through B3, A3 and G3 back to A3 over D3. This is a direct change in the decision to ornament. Later contacts also change. |

The second figure begins at 1.605 s in both full takes. The [decision trace](contrast/README.md) distinguishes a withdrawn proposal from a changed draw outcome. The [sampler](excerpts.json) and [fresh Play test](live.json) both show the differences. Neither example establishes that a sicilienne should be more elaborate.

## The shared request

The [earlier serializer](behavior/README.md) used the genre for defaults, then discarded its name. With settings fixed, a title change sent identical requests. The [local snapshot](../../dev/serve.py) now forwards the existing editor's genre in the ordinary configuration. The [model](style50.py) recognizes the French, Italian and Spanish names of all four dances. There is no new selector, alternate reader or automatic pulse study.

* All 192 paired serializer checks gained only a style field on the repeated-score panel. All 64 [native calls](dispatch/README.md) reproduced R049 with explicit style. The 64 complete retained sevenths included 56 with at least 80 ms of full support. Passacaille reached all 150 of its candidate scores, but the existing placement fit has no passacaille coefficient.
* In [the broader search](contrast/README.md), first-stage probabilities changed on 74 of 80 triple-meter pairs and 75 of 80 compound-meter pairs. Only two actual performances differed. An additional 24 exploratory triple-meter pairs remained identical. The older separate pulse model affected other voices in many readings. It remains a diagnostic.
* A marked single-pass ending was being folded into the body when a saved score was played afresh. That erased the lower turn in seed 50115. The development serializer preserves an explicitly marked final note after figure conversion. In [156 configuration checks](ending.json) the boundary changed in exactly 25 marked single-pass cases, including bare bass, unison and divided figures. The other 131 kept the previous boundary. No default ending is inferred.
* All four fresh Play results matched the named takes. Both open-ended 3/4 tests passed the original genre and the verified hand from opening through continuation to a closed final statement. Their playback seeds are independently drawn. Their sounds cannot be compared as matched pairs.
* [397 regressions](checks.json), [405 delivered seeds](accepted.json), [six measured memory contrasts](returns.json), [80 alias calls](aliases.json), [worker](worker.json), [saved score](route.json), 36 figure choices and 280 listening links passed. Production code and public controls are unchanged.

## What the scores support

The [historical evidence](history/README.md) motivated a narrower prediction. Within a full pulse beginning on an attack and containing exactly two attack times, how often does the next attack fall at the half pulse in 3/4 or at two thirds in 6/8? [Extraction](events.py) uses the earlier licensed upper-staff editions and the [additional keyboard parts](sources/README.md). Counts retain exact rational positions. The two staves of one work do not supply two independent works. Supplements are withheld, and the matching melody is excluded when evaluating a keyboard part. The older credits, licenses and source hashes are in [R025](../round025/dances/sources.json), [R027](../round027/styles/siciliano.json), [R033](../round033/inventory.json) and the [supplement ledger](sources/sources.json).

| Exact phase within a two-attack pulse | Hits / pulses | Position only | Add title |
|---|---:|---:|---:|
| Chaconne, half | 193 / 291 | .722 | .769 |
| Passacaille, half | 82 / 87 | .397 | .215 |
| Sicilienne, two thirds | 11 / 13 | .580 | .705 |
| Gigue, two thirds | 52 / 64 | 1.414 | 2.175 |

The last two columns are [mean held-work log losses](phase.json), lower is better. Each contributing work has equal weight. Sparse strata matter. Two 6/8 gigues supplied no two-attack pulses. Just six such pulses remained in the two added sicilienne keyboard parts. [Adjacent upper motion](sources/results.json) also worsened with title on the composer-held triple and work-held compound tests. Both proposals failed the planned test. Neither changed the automatic player.

## Reproduce

Build [R049](../round049/README.md#reproduce) and keep its listening links. The paired [baseline](behavior/README.md), [dispatch](dispatch/README.md), [contrast](contrast/README.md) and [keyboard source](sources/README.md) reports give their own protocols. Run the contrast screen before creating takes. The original serializer comparison uses the archived seven-line change. The final server adds a second, separately verified finish change. Both deltas are stored under behavior.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round050
py=.venv/bin/python
"$py" -IB "$D/events.py"
"$py" -IB "$D/phase.py"
player=$("$py" -IB "$D/build.py")
"$py" -IB pretrain/round043/regression.py "$player"
for test in accepted returns aliases auditions; do "$py" -IB "$D/$test.py" "$player"; done
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8799 --player "$player" --takes local/round050/links.json
~~~

With the reference on port 8765, run in another shell.

~~~sh
D=pretrain/round050
node pretrain/round028/worker.mjs 8799 "$D"
node "$D/routes.mjs" 8799
node "$D/excerpts.mjs" 8799
node pretrain/round030/listen/route.mjs 8799 "$D"
node "$D/live.mjs" 8799
node dev/check-figures.mjs 8799 8765
.venv/bin/python -IB "$D/ending.py" local/round050/player-6e58f7de94af
.venv/bin/python -IB "$D/receipt.py"
~~~
