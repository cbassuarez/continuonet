# The price of a reliable third

**All 76 repaired arrivals play the two moving notes just once.** Before repair, 62 of those arrivals had at least one upper attack beyond placement, spread or resolution. Afterwards there are none. Across those 76 positions there were 22 first thirds more than 200 ms late. R036 removes all 22 delays. No version lacks a third for the entire slot.

[Plan](PLAN.md) · [Results](results.json) · [Method](check.py)

| Originally faulty joins | Right-hand attacks R034 → R036 | Attacks beyond basic support | Positions with those attacks | Attacks outside the upper grip |
|---|---:|---:|---:|---:|
| Chord before 763 | 408 → 467 | 339 → 391 | 71 → 72 | 134 → 167 |
| 763 | 423 → 341 | 351 → 245 | 68 → 50 | 119 → 90 |
| Arrival | 394 → 152 | 273 → 0 | 62 → 0 | 87 → 0 |

Some work moves earlier. Only a small part of the lost motion is recovered that way. Of the 45 other joins in the same performances that **already passed**, the number of arrivals with extra activity falls from 23 to 14. The count of explicit new omissions alone understates this cost.

These 45 requests were selected because preparation changed their result, and they include many repetitions of the same exercises. Each attack count comes from verified MIDI, checked against the named action on the identical key and interval. The reader's action classes are proxies. The outside count uses pitch classes, which can include passing dissonances. The third delay is to the first right-hand third in any octave, even if already held. These measurements say nothing about whether half cadences generally deserve more ornament than tonic endings.

From the repository root, run the [R036 replay](../README.md#reproduce) and then `.venv/bin/python -IB pretrain/round036/activity/check.py local/round036/player-cda27cae649a`. The per-slot measurements are in `local/round036/activity.json`.
