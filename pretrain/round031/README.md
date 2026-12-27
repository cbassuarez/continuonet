# ContinuoNet R031 · A bass turn before the half cadence

[Dev player](http://127.0.0.1:8781/labs/continuonet/) · [Previous player](http://127.0.0.1:8780/labs/continuonet/) · [Training plan](PLAN.md) · [Verification](receipt.json)

**The player now checks that all three notes of a requested bass turn can actually sound.** An earlier bug could shorten the principal and still claim the turn after a rest or edit had removed the other two attacks. When the turn cannot survive, the complete original bass is available. This applies within the same reader on both keyboards and across separately scheduled statements. The public site is unchanged.

## Listen

Play each reading from the beginning. At **2.87 s**, compare the sustained E♭3 with **E♭3–D3–E♭3**. The last E♭ sounds for another 724 ms. Listen for the low A♭ at **3.77 s** and G in the bass at **5.91 s**. Does the restored E♭ leave the A♭ clear?

| C minor, seed 71102 | Original | Lower turn |
|---|---|---|
| G major arrival | [Plain](http://127.0.0.1:8781/listen/flank-major-plain) | [Pincé](http://127.0.0.1:8781/listen/flank-major-pince) |
| G minor arrival | [Plain](http://127.0.0.1:8781/listen/flank-minor-plain) | [Pincé](http://127.0.0.1:8781/listen/flank-minor-pince) |

The same two fingers play 2–3–2. Within each row all 22 other contacts, releases, fingers and the entire clock agree. The protected approach is G–C–F over A♭. The reader keeps G sounding across the join and reaches G–B♮–D or G–B♭–D over G. The two rows differ in upper preparation and final length as well as the third. Use the columns within a row to judge the bass change.

The [measured return studies](../round030/README.md#listen) are also available on this player. Hear the earlier stroke change the figure **eight** bass events later [A](http://127.0.0.1:8781/listen/earlier-8-rise-harpsichord-320051-plain) · [B](http://127.0.0.1:8781/listen/earlier-8-rise-harpsichord-320051-stroke) at **10.16 s** or **sixteen** later [A](http://127.0.0.1:8781/listen/earlier-16-neighbor-harpsichord-320030-plain) · [B](http://127.0.0.1:8781/listen/earlier-16-neighbor-harpsichord-320030-stroke) at **15.80 s**. Both sixteen-event examples in the full panel share the same target seed. The longer memory correction and lower turn remain explicit studies. Ordinary Play carries the hand, outstanding resolutions and measured history.

## Decisions

* **Placement.** On [the initial 96 readings](physical/README.md), 21 admissible turns came before tonic approaches. Each had only one playable site. A ranking could never decide to leave it plain. A second panel deliberately allows more room in front of a descending semitone. Four clean retained-seventh readings support this intervention. Keep the approach and arrival protected. Avoid putting the destination in the bass early.
* **Evidence.** In the [joint keyboard inventory](evidence/README.md), none of the 14 compatible training groups supplied a marked bass on the designated cadence or two preceding attacks. Concert basses and different digital editions remain separate. The evidence does not justify decorating every fifth more intensely. A written minor landing remains a special case.
* **Training.** On the [exposed lower staff](mark/README.md), estimating the frequency of written marks from earlier attacks helped in all eight test collections. Adding melodic motion lost on mean log loss to a simpler adapting model of register, duration and meter. The predeclared transfer check failed. Neither score model controls spontaneous bass playing. Eight-bit rounding changed nine threshold decisions in 42,926 test attacks.
* **Physical continuity.** [The fix](commit31.py) screens discarded events before ranking, checks every projected candidate before accepting it and checks the actual retained hand after the join. [25 directed tests](streamtests/README.md) on one study had 14 false applications in R030 and none in R031. All 15 declined cases kept their paired plain schedule. All ten accepted cases retained the same attacks and fingers. A projection callback must be deterministic. It may be evaluated on a candidate before commitment.
* **Audibility.** On the [actual browser sampler](tails.json), the changed bass contributed a measurable difference during the next A♭. Over its first 200 ms the difference was 12.6 and 12.1 dB below the respective stereo mixes. By the G arrivals it was 95 dB below. The natural versus flat band contrast was +27.3 and −10.6 dB with or without the turn. These measurements do not establish bass clarity by ear. The [release experiment](../round032/README.md) compared four shorter returns. None met its target.

## Verification

All 129 inherited performances were regenerated with identical schedules. The four examples bring the [set](takes.json) to 133 performances and 9,528 notes. [The browser](browser.json) matched 17 native cut and edit cases, and the four full examples through the worker, saved score, moving bass and keyboard. The remaining native adversarial edits include synthetic one-tick changes outside the editor. The ordinary and diagnostic routes matched, all 36 figure tests played, and the descending tetrachord, chromatic lament and custom score completed the browser checks. [Parity](parity.json) covers 185 direct and 220 adapter cases. The [cadence checks](checks.json) cover 384 targeted readings and 13 controls. Nothing was deployed.

The [triplicate sampler](noise.json) passed 53 of 54 gesture comparisons. Both new bass comparisons passed. The same older history-pulse pair as in R030 exceeded the earlier peak-difference bound at frame 341342. The [16 renders per side](listen/repeat.json) put the median prefix difference at 0.000000268, the same-input peak variation at 0.0000468, and the later change at 0.5954. The [combined report](sound.json) retains the original row and substitutes just the balanced measurement in its summary. Individual browser renders still vary.

## Reproduce

Use the [local lab](../../dev/README.md), sealed R030 archive and local R030 take source. Use the separate [mark](mark/README.md), [evidence](evidence/README.md) and [physical](physical/README.md) instructions to reproduce training and inventories. The same archive runs under native Python and Pyodide. Keep `player` and `D` set in the second terminal.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round031
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/streamtests/probe.py" "$player"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --port 8781 --whole --player "$player" \
  --takes "local/round031/takes-$(basename "$player")/links.json"
~~~

In the other terminal run the measurements. The sampler command exits nonzero and writes its complete evidence to `noise.json` if a gesture fails. The repeat test accepts only the previously identified history-pulse case for replacement and uses the unchanged threshold.

~~~sh
node "$D/check.mjs" 8781
node "$D/tails.mjs" 8781
node dev/check.mjs 8781
node dev/check.mjs 8781 --plain
node dev/check-figures.mjs 8781
node dev/check-play.mjs 8781
node pretrain/round028/worker.mjs 8781 "$D"
node pretrain/round028/sound.mjs 8781 "$D"
# Only for a fresh noise.json with the one history-pulse failure
node pretrain/round030/listen/repeat.mjs 8781 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~

To request this intervention in the unpacked reader, use `reader.chains('C3*2 F3 Eb3 | Ab2:763*2 G2:85n3*2', key='Cm', school='continuo', meter=4, bpm=70, seed=71102, instrument='harpsichord', continuation={}, pince={'event':2})`. Omit `pince` for the control. Use `G2:853*2` for the written minor landing. Indices start at zero.
