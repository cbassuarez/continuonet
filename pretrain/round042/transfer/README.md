# R042 ordinary returns

**No emitted change in 96 paired returns.** Every saved performance, finger assignment, and committed state matched R041. All three R042 builds also agreed on every captured field. These are replays of one frozen panel. All terminal tonics already carried an authentic cadence mark so this panel cannot isolate the final correction to unmarked endings.

| Reader | Jobs delivered | Returns with offers | Offers at 8 / 16 | Draws changed | Performances changed vs R041 |
| --- | ---: | ---: | ---: | ---: | ---: |
| R041 724c04d7e33e | 192 | — | — | — | — |
| R042 4e60ab05055a | 192 | 75 | 60 / 100 | 1 | 0 |
| R042 bedb477d290b | 192 | 75 | 60 / 100 | 1 | 0 |
| R042 9dbbd899f0ff | 192 | 75 | 60 / 100 | 1 | 0 |

The twelve original lines each used four predetermined pairs of seeds on two keyboards. The first job retained one body with a two-position preview. Its actual returned state went through JSON into the second job, which repeated the body and closed on the tonic. Each reader saw the same 1,152 recurring written positions with one- or two-quarter durations. No manual retries or study overrides.

The 160 offers started from 115 free, 31 plain and 14 ornament entries. At index 17, event 2, the A minor harpsichord return changed plain to free at lag eight. The solver declined for identical upper pitches. That draw still switched when the old cue was muted. The other 95 returns had 82 unchanged decisions and 13 without a draw. Replaying the same noisy draw values under recent, timing, prior-muted and cue-muted scores produced 0, 5, 3 and 1 differences from the original choice. Those are offline decisions only.

At a common second seed, 31 paired sites differed in old activity while matching the four recent observation vectors. Both sides received offers at seven sites. Ten sites across three seed pairs also matched every earlier second-statement key, release, assignment and tempo change through at least four positions. Six lay on or next to protected events. None of the ten received offers. These natural pairs cannot isolate the old cue or demonstrate audible recall.

Per archive the independent checks covered 11,041 committed contacts, a continuous two-job keyboard timeline with pause, 117 resolved cross-cut pitches, 64 retained seventh joins, 96 complete tonic arrivals and 81 specified final motions. All 141 internal entrance refusals remained identical. No job failed. These checks concern MIDI and the physical model. Human listening is outside this comparison.

## Reproduce

Run from the repository root with the extracted archives and matching zip files present. The initial freeze command verifies existing pins. Full job records and per-offer comparisons remain under `local/round042/transfer`. Each compact player report pins its capture and evaluation.

```sh
t=pretrain/round042/transfer
.venv/bin/python -IB "$t/freeze.py"
.venv/bin/python -IB "$t/run.py" local/round041/player-724c04d7e33e
.venv/bin/python -IB "$t/evidence.py"
for player in local/round042/player-4e60ab05055a local/round042/player-bedb477d290b local/round042/player-9dbbd899f0ff
do
  .venv/bin/python -IB "$t/run.py" "$player"
  .venv/bin/python -IB "$t/compare.py" "$player"
done
```
