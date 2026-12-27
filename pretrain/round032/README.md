# How much of the turned bass reaches the next attack?

**Keep the existing release.** None of the four fixed cuts met the [predeclared test](PLAN.md). The longer cuts often removed too much of the principal to remain admissible. An exploratory comparison with the plain bass suggests a smaller change is worth hearing separately. There is no new player, automatic policy or listener verdict in this round.

[Playable R031 examples](../round031/README.md#listen) · [Physical controls](panel/README.md) · [Raw sampler measurements](render.json) · [Results](results.json)

## What changed

Each lower turn comes from a verified R031 performance. Shorten only the last key of the three attacks, and change only its release tick. Keep the downstroke, written approach, upper hand, fingering, tempo and next bass fixed. Require 310 ms and 55% of the original principal duration after the return. The 70 uncut turns and 246 of 280 shortened versions passed the complete native checks. Retain a refusal as zero improvement.

For every comparison, render the actual stereo harpsichord from the start of the piece through the first 180 ms of the following bass. All 70 schedules use the same frozen site sampler and ordinary sample buffers, without the five-millisecond rounding of a saved link. Render once without the earlier bass slot, and again without that slot or the next bass. Their difference defines the incoming bass reference. Subtract the first of those renders from each complete version to estimate the earlier bass contribution. Compare the two powers over both channels, either wideband or after a 300 Hz first-order low pass. The compressor makes this incremental measurement context dependent. It cannot tell us what a listener hears as muddy. The largest difference between identical replays was 116.5 dB below the incoming reference.

[The earlier R031 measurement](../round031/tails.json) directly compared two complete mixes with each other, over 200 ms, relative to the whole mix. Its numerical scale differs from this test.

## Calibration

| Earlier release | Eligible sites | Median reduction | Median low-band reduction | Sites improving by at least 3 dB |
|---|---:|---:|---:|---:|
| 40 ms | 48/49 | 1.80 dB | 1.75 dB | 0/49 |
| 80 ms | 46/49 | 2.99 dB | 3.02 dB | 23/49 |
| 120 ms | 43/49 | 3.67 dB | 3.86 dB | 32/49 |
| 160 ms | 35/49 | 3.72 dB | 3.91 dB | 31/49 |

The planned minimum was a 6 dB median, a 3 dB improvement at 80% of sites, and 85% mechanical coverage. No wideband measurement reached a 6 dB improvement even individually. The best eligible site was 5.62 dB better. The 160 ms cut also failed coverage. No interval qualified for the transfer test. All original repeated designs, paired qualities and related draws remain identifiable. Only 32 plain performances generated the 49 calibration positions. Eight of the 21 evaluation readings reuse a written line from development. Four duplicates were removed.

## Comparison with an unornamented bass

This comparison was added after inspecting the calibration measurements. It asks a different question. How much *extra* sound does rearticulating the original key leave behind, compared with just holding it?

The uncut turn left 1.19 dB more wideband energy at the next bass in the median calibration pair and 1.56 dB more in the median evaluation pair. At 40 ms the corresponding differences from plain were −0.61 and +0.12 dB. The number within 1 dB of plain rose from 8 to 35 of 49, and from 0 to 16 of 21. This could reflect a useful articulation, or simply reduced sustain. The comparison is descriptive. It cannot retroactively change the rejection criterion.

In the two C minor controls at seed 71102, E♭3 returns before the A♭2–G2 approach. Uncut, the residue relative to incoming A♭ measured −9.28 dB for the major destination and −9.16 dB for the minor. The comparable plain bass measured −10.95 and −10.82 dB. A 40 ms earlier release gave −11.26 and −11.15 dB. Test whether listeners actually prefer that spacing before treating it as a musical advantage. The R031 links still play the full uncut turn.

## Reproduction

Use the [R031 archive and loopback server](../round031/README.md#reproduce) and the local R027 and R031 panels. The reader and all public files remain untouched.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round032
.venv/bin/python -IB "$D/panel/panel.py"
.venv/bin/python -IB "$D/panel/check.py"
node "$D/measure.mjs" 8781
.venv/bin/python -IB "$D/score.py"
~~~
