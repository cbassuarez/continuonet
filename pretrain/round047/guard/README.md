# R047 native bass-turn guards

The candidate `03ffe500868c` passed the [fixed checks](PLAN.md). The [R046 observations](r046.json) document the previous public call separately from applying the existing ornament to the completed ordinary plan. For all four exposed examples the [candidate](03ffe500868c.json) gave that expected result, with standalone and empty-continuation requests agreeing on MIDI, hands and all nine written joins.

| Existing exercise and event | R046 standalone | R047 standalone and empty continuation |
|---|---|---|
| R031 seed 813, event 2 | Isolated turn | Same isolated turn |
| R028 case 72, event 11 | Declined with one broken join | Played and kept all three joins |
| R038 case 34, event 21 | Played with two broken joins | Declined with unchanged ordinary plan |
| R039 case 57, event 2 | Correct MIDI with an unrelated finger change | Played with all other fingers fixed |

The check verified every unrelated assignment, voice, structure, clock, registration, counterpoint and directed cadence against the corresponding plain call. Explicit reference, explicit cadence and disabled anticipation preserved their prior behavior. The same five invalid requests were rejected, covering mixed opening, stroke, repeat, measured recall and a boolean event.

## Actual retained keys

[The 15 streamed pairs](03ffe500868c-stream.json) include a cut before the requested event, a later cut, explicit and ranked selection, identity, solo, rests, missing auxiliary or return, and a return shortened by one tick. Six applications retained D3, C3, D3 with fingers 3, 4, 3 at intervals [2880,2964), [2977,3045), [3064,3598). Nine declines preserved the exact plain continuation token. All projected intervals were compared with the retained events. The three calls with a prior hand preserved a real 48 ms pause. Reattaching the pruned earlier segment, clock and any transfers gave a complete key and fingering witness. Measured history remained identical to the paired plain call.

Changes to reported fingers, turn status, retained rows, history or delay invalidated the evidence. A stale input token and boolean cut were rejected. Cancellation during projection restored context and replay gave the same token. In [a separate nested call](03ffe500868c-reentry.json) the projection first accepted the turn, ran an independent whole request, then removed its return at final confirmation. The outer request declined and restored the plain schedule and token. The nested result matched an independent subsequent request.

This is a selected, single-thread native regression. It measures scheduled contacts and request isolation. It cannot determine historical appropriateness, acoustic clarity or browser output.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round047/guard
P=local/round047/player-03ffe500868c
.venv/bin/python -IB "$D/common.py" local/round046/player-6c38808a3485
.venv/bin/python -IB "$D/common.py" "$P"
.venv/bin/python -IB "$D/stream.py" "$P"
.venv/bin/python -IB "$D/reentry.py" "$P"
```
