# A closing ornament against a held note · R068

[Open the local player](http://127.0.0.1:8817/labs/continuonet/) · [Compare the previous player](http://127.0.0.1:8816/labs/continuonet/) · [Check the archive](candidate.json)

The hand can now keep one upper note down while two other voices alternate and one finishes with a shake. A tied soprano can leave the next part down free for the turn. The player first commits to its approach, including any preceding roll. It tests the figure on that exact grip in the same solver used by ordinary Play. A complete request takes priority. The learned closing forecast and timing models are unchanged. The new finger patterns are authored choices. The [performance study](study/README.md) found 18 compact three-key endings with one sustained part, zero matching returns and no basis for a new frequency estimate. Both listening references remain outside the corpus, fitting and evaluation.

## Listen

All seven choices came from ordinary Play. Each comparison contains the same seed with R067 first, R068 second. The time below marks the second pass.

| Passage | Comparison | What to follow |
|---|---|---|
| [A♭ to G major, then C minor](http://127.0.0.1:8817/listen/source-r068-major) | [6.24 s](../../local/round068/continuonet-r068-major.wav) | G4 stays on finger 5. Fingers 1 and 2 alternate C and E♭. Finger 3 adds the F above E♭. |
| [A♭ to G minor, then C minor](http://127.0.0.1:8817/listen/source-r068-minor) | [6.46 s](../../local/round068/continuonet-r068-minor.wav) | Same seed, written minor third over G, same closing figure. |
| [Across a held middle G](http://127.0.0.1:8817/listen/source-r068-through) | [6.39 s](../../local/round068/continuonet-r068-through.wav) | A short neighbor already worked. The alternating voices now come first. |
| [Harpsichord](http://127.0.0.1:8817/listen/source-r068-flourish) | [5.70 s](../../local/round068/continuonet-r068-flourish.wav) | Ten attacks beneath D. |
| [Organ](http://127.0.0.1:8817/listen/source-r068-organ) | [5.81 s](../../local/round068/continuonet-r068-organ.wav) | A single return. |
| [Shorter fallback](http://127.0.0.1:8817/listen/source-r068-grace) | [6.76 s](../../local/round068/continuonet-r068-grace.wav) | A flourish request becomes a neighbor. |
| [Unchanged spread](http://127.0.0.1:8817/listen/source-r068-control) | [Control measurement](audio.json) | The earlier placement of the chord still works. |

The first two examples are tonic endings after the stated local arrivals. The differences occur at the final C minor chord. The intermediate G chord is held constant between model versions. A change in the third alone is insufficient evidence for a general ordering of embellishment intensity.

## Results

The [original calls](hand/check68.py) include ordinary and directed readings. Of 2,592 calls, 588 had an ending before and 634 do now. Of 48 changed performances, 31 gained combined figures, five flourishes and ten short neighbors. Two former neighbors completed the combination originally requested. The moving part is internal in 24. All 605 rolls, ten links, earlier notes and fingers, held contacts, bass and clock survived. The [corruption checks](hand/integrity.json) reject 36 alterations across three live performances.

Two separate C minor panels informed development. An early trial displaced a complete ending on seed 680267 and chose a different roll when a later combination fit on 658096. Reserving the approach before the closing fingers restores both readings. The [transfer panel](hand/TRANSFER.md) was specified after freezing the corrected archive. Each key uses 50 other seeds with both thirds over the fifth, five predicted endings and two roll choices. The C minor panels additionally compare 763 with 63. The number of seeds is smaller than the number of settings.

| [Matched panel](hand/paired.json) | Delivered any requested movement or shorter fallback, before → after | Exact combination, before → after |
|---|---:|---:|
| [C minor, first](hand/contrast.json) | 92 → 130 of 160 | 3 → 32 of 40 |
| [C minor, later](hand/later.json) | 96 → 121 of 160 | 10 → 28 of 40 |
| [F minor](hand/Fm.json) | 53 → 67 of 80 | 2 → 17 of 20 |
| [E♭ minor](hand/Ebm.json) | 42 → 61 of 80 | 5 → 19 of 20 |
| [B♭ minor](hand/Bbm.json) | 44 → 60 of 80 | 8 → 16 of 20 |
| [G minor](hand/Gm.json) | 44 → 58 of 80 | 1 → 14 of 20 |

Across the four transpositions exact requests rose from 173 to 240 of 320. Full combinations rose from one to 33 of 40 after V and from 15 to 33 after v, with gains for 34 of the 40 seed pairs. The four keys retained 173 rolls. These are generated settings of one exercise. No performance frequency, historical attribution or listener preference follows from the result.

The [seventh audit](hand/support.json) checked the 600 readings with 763 in these panels. All 600 arrive on the written third with at least 80 ms of the complete harmony under the continuing seventh. On approach 559 have that full overlap on the carried attack, 40 play the full chord before returning to the carried pitch, and one B♭ minor example lacks simultaneous support before the change. Its G♭ bass releases 95 ticks before the upper F enters. Both archives reproduce it. The [eleven possible missing motions](hand/handoff068.json) all reach the pitch in a scheduled left-hand octave at the exact arrival.

All [400 regressions](regression.json) retained their MIDI. The [185 native and 220 site checks](accepted.json) passed. All [seven prompt checks](takes.json) returned the same notes and fingers when directed to play the realized choice. The [worker](worker.json), [fresh Play](fresh.json) and [score and sampler](route.json) reproduced them. All [423 private links](routes.json) resolve. The production UI and release are untouched.

## Reproduce

Use the local archives in [the R067 instructions](../round067/README.md) and the original site checkout. From the repository root in zsh, use the following sequence. Full extractions need the local licensed files. Cache stamps bind the player bytes and input lists. The receipt refers to the measured browser session.

~~~sh
y=.venv/bin/python
d=pretrain/round068
l=local/round068
p=$l/player-2895d3e4fd89
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
$y -IB $d/study/over68.py
$y -IB $d/build.py
$y -IB $d/hand/capture68.py 068
$y -IB $d/hand/contrast68.py
for v in 067 068; do
  $y -IB $d/hand/later68.py $v
  for k in Fm Ebm Bbm Gm; do $y -IB $d/hand/transfer68.py $v $k; done
  $y -IB $d/hand/handoff68.py $v
  $y -IB $d/auditions.py $v
done
for script in check68 integrity68 paired68 support68; do $y -IB $d/hand/$script.py; done
$y -IB $d/clock.py 068
$y -IB $d/accepted.py
$y -IB $d/regression.py
node pretrain/round024/pack.mjs "$p"
node $d/links.mjs "$p"
$y -B dev/check_server.py "$p"
$y -B dev/serve.py --whole --port 8817 --player "$p" --takes "$l/links.json"
~~~

Keep 8816 and 8817 available. With the same variables in another shell run the following checks.

~~~sh
node $d/audio.mjs 8817
node $d/worker.mjs 8817 $d 8816
node $d/routes.mjs 8817
node $d/fresh.mjs 8817
node pretrain/round054/route.mjs 8817 $d
$y -IB $d/verify.py --check
~~~
