# R069 · A strum inside the moving hand

[Open the local instrument](http://127.0.0.1:8818/labs/continuonet/) · [Player archive](../../local/round069/player-1b6cb4b6af96.zip) · [Musical instruction](PLAN.md) · [Checks](receipt.json)

**A continuous arpeggiando can brush three adjacent chord tones, release the hand, sweep back and return.** The player can continue into the next chord, re-enter over a new bass or combine the gesture with a decorated ending. This is a keyboard interpretation of a rasgueado-like movement. Its frequency is a design choice. The [available performance study](../round057/brush/README.md) gave no reliable training rate for this specific movement. Neither listening reference entered any fit, target, selection or measurement.

## Listen

These are ordinary readings. Click Play on each saved score. Each short WAV starts with R068 and repeats the same passage from R069 after a 650 ms space. The second pass begins at 5.65 s except in the two shorter examples shown. The recordings use the site's keyboard and samples.

| Performance | What to follow | Pair |
|---|---|---|
| [D major, seed 655357](http://127.0.0.1:8818/listen/source-r069-up) | G4, B4, D5 rise, fall and rise | [Up](../../local/round069/continuonet-r069-up.wav) |
| [Descending return, 655243](http://127.0.0.1:8818/listen/source-r069-down) | The high finger comes back after the second lift | [Down](../../local/round069/continuonet-r069-down.wav) |
| [G minor in 6/8, 657006](http://127.0.0.1:8818/listen/source-r069-neighbor) | A neighbor crosses into the next bass. Second pass at 5.10 s | [Across](../../local/round069/continuonet-r069-neighbor.wav) |
| [D major, 648292](http://127.0.0.1:8818/listen/source-r069-repeat) | A repeated pitch joins two chords | [Across](../../local/round069/continuonet-r069-repeat.wav) |
| [C minor, 622013](http://127.0.0.1:8818/listen/source-r069-return) | After the brush the roll runs on to the cadence | [Late brush](../../local/round069/continuonet-r069-return.wav) |
| [C minor, 680280](http://127.0.0.1:8818/listen/source-r069-coda) | The brush starts early. Second pass at 4.98 s. Follow the [complete take](../../local/round069/continuonet-r069-coda-full.wav) to the ornament on the final chord | [Early brush](../../local/round069/continuonet-r069-coda.wav) |
| [Control, 622003](http://127.0.0.1:8818/listen/source-r069-control) | The two versions play the same spread | [Complete control](../../local/round069/continuonet-r069-control-full.wav) |

## What changes

[The planner](plan69.py) reuses the compact three-note path of the existing short alternating stroke. [The hand](brush69.py) fits nine attacks to a passage of the original sweep lasting 750–920 ms. It keeps both edges, reserves both complete releases and tests the real keybed before accepting the change. The moving voice, the next grip, earlier pitch samples and the learned sustain policy are checked together. Earlier trials lost the rising direction or let a tempo change remove a later note. The final guard checks the full schedule and rejects those changes.

| Comparison with R068 | Calls | Delivered rolls | Barline links | Decorated endings | New three-stroke passages |
|---|---:|---:|---:|---:|---:|
| Development including the exposed 240-call screen | 3,632 | 1,084 | 11 | 1,238 | 44 |
| [Reserved seeds on 16 inputs](hand/TRANSFER.md) | 320 | 178 | 0 | 122 | 8 |

Across the 52 passages, 16 rose first and 36 fell first. Five also crossed a bar with a neighbor or repetition. All eight fresh examples continued into another harmony. A separate detector read all three sweeps from played contacts. Earlier deliveries, bass, voicings, contact counts, directed motions and registrations survived. [Later timing](hand/after.json) changed after 39 passages by at most 4.053 ms. No subsequent pitch or block membership changed. The selection intentionally includes many opportunities to roll. These counts cannot estimate ordinary frequency. The [twelve warnings](hand/handoff069.json) are the same octave handoffs to the left thumb flagged by the older right-only test. Each overlaps the moving bass and other upper arrival by more than 80 ms.

The [timing check](hand/adverse.json) placed each of 12 shapes in the same elapsed window at six tick rates from 48 to 144 BPM. Largest contact spread was 2.084 ms or less. All 120 corrupted cases failed. This isolates tick rounding. [Changing the whole interpretation](hand/span.json) can also change the shape selected. Of 16 tempo readings of the same C minor example, three used a reversing brush.

## The retained seventh

In B♭ minor with a minor dominant, one stationary F entered after the G♭ bass had already lifted. [The correction](meet69.py) moves that one attack earlier, preserving its release, the lower voices and the resolution. At 73 BPM the complete chord now sounds for 81.5 ms before the change. [Hear the two approaches](../../local/round069/continuonet-r069-support.wav). Across 40 checks in four keys, five tempi and both qualities, all four gaps closed. B♭ minor is absent from the site's menu. Both qualities ran through the same worker and the corrected example through the same sampler. The production controls are unchanged.

## Evidence and reproduction

One Python reader serves ordinary and directed performance. Reissuing each of the nine plans explicitly gave identical MIDI and hand assignments. Native and worker outputs agree on both versions. The seven public-key examples also passed fresh worker calls and scheduled the passage on the existing score. The link bank contains 430 performances. The 400 regression calls returned identical MIDI. [Earlier repertoire](accepted.json) covers 185 native and 220 bridge calls. These are implementation checks. There has been no listener vote or release.

Start with the R068 study files and captured panels, using the existing local environment from the project root.

~~~sh
y=.venv/bin/python
d=pretrain/round069
l=local/round069
p=$l/player-1b6cb4b6af96
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
$y -IB $d/build.py
$y -IB $d/hand/panel69.py 068 unseen
$y -IB $d/hand/panel69.py 069 ordinary fresh new long draw1 draw2 draw3 draw4 draw5 contrast later Fm Ebm Bbm Gm unseen
for v in 068 069; do
  $y -IB $d/hand/confirm69.py $v 0
  $y -IB $d/hand/confirm69.py $v 1
  $y -IB $d/hand/handoff69.py $v
  $y -IB $d/hand/span69.py $v
  $y -IB $d/auditions.py $v
done
for script in check69 adverse69 after69 span69; do $y -IB $d/hand/$script.py; done
$y -IB $d/clock.py 069
$y -IB $d/accepted.py
$y -IB $d/regression.py
node pretrain/round024/pack.mjs "$p"
node $d/links.mjs "$p"
$y -B dev/check_server.py "$p"
$y -B dev/serve.py --whole --port 8818 --player "$p" --takes "$l/links.json"
~~~

Keep R068 on 8817 for comparison. Use the same variables in the other shell.

~~~sh
node $d/audio.mjs 8818
node $d/worker.mjs 8818 $d 8817
node $d/routes.mjs 8818
node $d/fresh.mjs 8818
node pretrain/round054/route.mjs 8818 $d
$y -IB $d/verify.py --check
~~~
