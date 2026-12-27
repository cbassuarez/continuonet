# ContinuoNet R033 · The second upper attack

[Open the local checkpoint](http://127.0.0.1:8782/labs/continuonet/) · [Plan](PLAN.md) · [Training results](results.json) · [Held performances](recognize/README.md) · [Keyboard checks](behavior/DELIVERY.md)

**The 6/8 exercises have a recognizable timing difference. The 3/4 pair remains unresolved.** A classifier using only the right hand recognized sicilienne versus gigue in 81.25% of held cases on each keyboard, even at a fixed tempo. Chaconne versus passacaille scored 50%. The new title study stays explicit. Its source predictions failed important independent checks.

## Listen

Each link opens the same ordinary score player. Play a pair from the beginning. In the fixed pairs every pitch, release tick, bass contact, register and tempo message matches. Only two upper attacks move in each pair.

| Written bass in C | Controlled quarter at 80 | With the player's tempo response |
|---|---|---|
| 3/4, seed 3320 | [Chaconne](http://127.0.0.1:8782/listen/fixed-dance-chaconne) · [Passacaille](http://127.0.0.1:8782/listen/fixed-dance-passacaille) | [Chaconne](http://127.0.0.1:8782/listen/source-dance-chaconne) · [Passacaille](http://127.0.0.1:8782/listen/source-dance-passacaille) |
| 6/8, seed 3333 | [Sicilienne](http://127.0.0.1:8782/listen/fixed-dance-sicilienne) · [Gigue](http://127.0.0.1:8782/listen/fixed-dance-gigue) | [Sicilienne](http://127.0.0.1:8782/listen/source-dance-sicilienne) · [Gigue](http://127.0.0.1:8782/listen/source-dance-gigue) |

* In 3/4, listen over the F bass at 4.5 seconds. The chaconne plays the three upper keys together. In the passacaille they arrive at 0, 187.5 and 375 ms from the bass.
* In 6/8, listen from the first key. E enters with C in the sicilienne, then 375 ms after C in the gigue. G enters at 750 ms in both. At nine seconds the A over D comes 187.5 ms earlier in the gigue.

These are [selected examples](takes.json) on an original exercise. Starting at seed 3300, the first matches passed isolation, attribution and matching first-entrance tests. The selection log retains all skipped seeds. The diagnostic clock is set before generation. The four adaptive examples use raw worker requests and allow subsequent tempo changes. In particular the rare 3/4 example cannot stand in for the 48-pair test. No listener has judged the result here.

## What was trained

The [inventory](inventory.json) retains work identities, title groups, editorial roles and source digests. [Collection](collect.py) reuses the screened [edition ledger](../round025/dances/sources.json) and the [anonymous comparison](../round027/styles/SICILIANO.md). It reads the keyboard staff on the Lully passacaille. It retains rhythm only. A new upper attack on a pulse anchors each observation. The target is the next attack before halfway, at halfway, after halfway or absent. A second head estimates another attack given that one. The context includes the position, meter, preceding pulse's actual attack count and title. Quiet pulses still update the context. No score material or recording is in the new weights.

[Training](learn.py) fits a separate four-class and conditional binary model for simple and compound pulses. Each score belongs wholly to one composer fold. Mass is capped at 100 observations per composer across works. The table gives cross-entropy in nats per anchored pulse, averaged over works within composer, then composers. Lower is better.

| Dance | Fit composers | Pulses | History only | With title | Swapped title | Brier before → after |
|---|---:|---:|---:|---:|---:|---:|
| Chaconne | 3 | 874 | 1.134 | 1.110 | 1.291 | .610 → .608 |
| Passacaille | 2 | 429 | 1.004 | 1.685 | .990 | .551 → .813 |
| Sicilienne | 3 | 123 | 2.237 | 1.948 | 2.748 | 1.070 → .969 |
| Gigue | 4 | 2,216 | .878 | .751 | 2.283 | .443 → .394 |

Only the pooled compound comparison cleared both within-collection tests, including distinct consecutive rhythms. **In 6/8 alone, sicilienne loss rose from 1.630 to 1.852.** Pooled gains depend on the 12/8 observations. The conditional third head also had mixed results. The anonymous sicilienne checks favored the title, but both Couperin titles lost to title-free history. [Two additional keyboard parts](bass/TRANSFER.md) worsened from 1.365 to 1.962 in a later check. Roles and small composer counts confound the title effect. The [bass study](bass/README.md) provided no reason to change the written left hand. These are written onset distributions, with no evidence that a composer intended those onsets as keyboard arpeggios.

## What was played

Use the unpacked archive with its working directory set to the player. On the same reader, call e.g. `reader.chains("C3*3 | A2*3 | F2*3 | E2:6*3 | D3*3 | G2*3", finish="C3*3", key="C", meter="6/8", bpm=80, seed=3333, timing="micro", style="gigue", upper="dance")`. The `pulse` option removes the title term, and `dance8` uses signed-byte slopes with retained intercepts and scales. No intervention is selected in ordinary use. The [aliases](pulse33.py) resolve only within their supported meters. Every one of the 288 off-meter controls matched R031. The raw requested spelling stays in the trace.

The [placement audit](behavior/README.md) found that the older label effect was often canceled by position within duration groups. The [new offer](music33.py) operates directly on the spacing of fresh upper keys. A free long harmony can open as a grip before a moving line is generated. An early offer leaves the next slot to the ordinary scheduler. An otherwise plain projected chord can also open. The first key, pitches, order, releases and bass of that grip stay fixed. The alternative of selecting an early grip can itself displace a line. This is why every within-title comparison uses the same intervention, with the legacy style set to neutral and common draws indexed by seed and position.

No held key, written resolution, masked position or end slot is available to that offer. The engine verifies the keybed and finger solution before commitment. It checks proposed contacts against decoded MIDI and rebuilds pulse history after the last retry. The separate [159-request test](behavior/sealed.json) confirmed all 192 retained proposals, including 170 openings. Of the 192 offers, 186 came from the early grip. The two most mobile recognition grounds scored at chance. All 52 matched float and quantized schedules agreed in that test. A deliberately selected draw near a boundary, seed 33415, moved one entry by 240 ticks. Byte slopes remain optional.

The [locked recognition panel](recognize/PLAN.md) holds out every performance sharing either the test seed or the test ground. No tempo, pitch or label metadata enters the classifier. It refits under all 256 whole-ground swaps. The initial 3/4 result was chance on 47 completed pairs per clock, with four requests refused across both titles and clocks. The 6/8 result was 81.25% on each clock, one-sided p = .03125. This is the secondary comparison on eight lines, with the same lines reused under both clocks.

The [release repair](commit33.py) protects the terminal contact of an accepted ornament. The four refusals became simpler performances with no claimed closing turn. All 716 prior deliveries matched exactly in the [replay](recognize/repair.json). In 6/8 only 32 of 48 pairs had different contacts, limiting exact recognition to 83.33%. At fixed tempo, 20 pairs differed just in upper attack times. Dotted three-attack groups occurred 44 versus 2 times, equal groups 10 versus 52, with 3,247 versus 3,250 total upper strikes. Every changed adaptive pair also changed later tempo. In 3/4 only one of 48 pairs changed.

A [separate 208-request check](releases-646faf48671a.json) retained 196 ordinary readings exactly. It also reproduced twelve older refusals on two exercises where a different finger had an obligation under the turn. See [the release traces](behavior/LIFTS.md) and [R034](../round034/README.md).

## Reproduce

Use the project environment, R031 archive and saved sources. [Collection](collect.py) needs the previously screened local editions. The sealed player builds directly with the fitted weights. The original candidate is retained for the exposed-panel comparison.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round033
.venv/bin/python -IB "$D/collect.py"
.venv/bin/python -IB "$D/learn.py"
first=$(.venv/bin/python -IB "$D/build.py" --original)
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/behavior/stock.py"
.venv/bin/python -IB "$D/releases.py" "$first"
.venv/bin/python -IB "$D/releases.py" "$player"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8782 --player "$player" \
  --takes "local/round033/takes-$(basename "$player")/links.json"
~~~

Reproduce the [recognition](recognize/README.md) and [delivery](behavior/DELIVERY.md) panels and use another terminal with the same variables for the browser tests.

~~~sh
node "$D/play.mjs" 8782 "$D"
node dev/check.mjs 8782
node dev/check.mjs 8782 --plain
node dev/check-figures.mjs 8782
node dev/check-play.mjs 8782
node pretrain/round028/worker.mjs 8782 "$D"
node pretrain/round028/sound.mjs 8782 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~
