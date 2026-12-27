# Keep the next grip while the fifth rings

[A major third](http://127.0.0.1:8842/listen/source-r152-answer-major) and [a minor third](http://127.0.0.1:8842/listen/source-r152-answer-minor) arrive at 12.545 seconds. The last turn comes to rest on D in one and B flat in the other. The finger it reaches stays in place while the other two take up the harmony. [A fuller answer](http://127.0.0.1:8842/listen/source-r152-full-major) begins at 16.573 seconds. The harmonic support is more distinct. I hear a regular alternation in the sparse takes.

## Technique

Remember the actual spread in the following grip as one option in the ordinary long-note rehearsal. The candidate must keep that position, the same role and keys, and meet the original time limits for every contact. The reader proposes the previous starts before committing the spread. All releases and obligations still come from the new trial. Require an exact match after reconnecting only the proposed retakes, then the full hand check. No change to the player interface, learned weights or the planning of the next section.

## Comparisons

| Exercise panel | R148 | R149 | R150 | R151 | R152 |
| --- | ---: | ---: | ---: | ---: | ---: |
| First 96 | 48 | 53 | 56 | 56 | 56 |
| Next 144 | 69 | 75 | 75 | 78 | 78 |
| Four more families, 96 | 33 | 36 | 36 | 38 | 38 |
| Four fresh families, 192 | 120 | | | | 128 |

These are complete, verified retained-seventh arrivals by the [R148 definition](../round148/README.md). All earlier successes survived. The 108 separate controls were unchanged. On 26 of the 32 changed readings the earlier hand held a single pre-existing note longer. The other six kept the complete earlier schedule. All changed readings preserved the clock, bass, written score, gesture classes and directed motions.

R152 alone recovered no extra connections over R151 in development. It changed eight schedules by remembering the next spread. Six are the [listening examples](takes152.py). Their exact original hands and tempo can be recovered by reversing 51 extra strokes. Estimated cumulative time with no direct upper sound in these six fell from 31.19 to 2.10 seconds. The [sampler check](audio.mjs) separately rendered only the upper contacts, including the room, key releases and original gains. Across the six arrivals, 100 ms windows at 25 ms steps below −50 dBFS totaled 28.425 seconds in R151 and .225 seconds in R152. These selected examples measure how much the sound changed in these passages. The listening controls use R151. Earlier player links on the server are inherited from R148.

The new 192-request comparison froze R152 before the first run. Gains were 1, 2, 1 and 4 by family and four per third. **None required the remembered spread.** This supports the combined earlier changes only. In these eight the arrival had 74 attacks instead of 82. Two small dry gaps increased. Total estimated uncovered time fell from 4.75 seconds to .20 seconds. Four families with related transpositions are a small transfer test.

## Check

```sh
.venv/bin/python -IB pretrain/round152/verify152.py
```

This rebuilds R149 through R152 from their pinned predecessors and verifies the local captures and [summary](proof.json). Recreate captures with [retained143.py](../round143/retained143.py), passing a reader number then transfer, later, further or guard separately. The unseen panel compares 148 and 152 only. [trace149.py](../round149/trace149.py) also takes 148 and each of the first three names. Use one new interpreter per capture. The earlier reader remains immutable. All six fresh plays and saved replays confirmed 366 contacts, including sampler checks on the 51 new attacks. The separate 576 style comparisons, 364 section observations, 274 division checks, repeat and join checks confirm the R148 controls.
