# An observed rank can change without changing the next notes

[Plan](PLAN.md) · [Single-process test](check.py) · [Results](results.json)

All eight exposed requests on sealed player `724c04d7e33e` passed. The right-hand rank is zero-based from the bottom. The earlier detector reported the wrong rank in four readings, including one of the five transfers. Six changed family. Only the three readings needing an additional timing tick differed in MIDI from R040.

| Earlier panel | Earlier → heard rank | Earlier → heard family | Shift, nearest → ceiling in ticks | Joint / final ms |
|---|---|---|---|---|
| R038 #40 | 2 → 1 | Plain → neighbor | −153 → −154 | 772.74 / 100.89 |
| R038 #44 | 2 → 1 | Plain → neighbor | 0 → 0 | 993.17 / 279.15 |
| R039 #95 | 0 → 1 | Grace → neighbor | −87 → −87 | 1048.94 / 100.35 |
| R040 #7 | 2 → 2 | Neighbor → neighbor | 17 → 18 | 150.87 / 530.97 |
| R040 #17 | 2 → 2 | Plain → neighbor | 0 → 0 | 1191.89 / 720.08 |
| R040 #18 | 2 → 2 | Plain → closed line | −606 → −607 | 1051.24 / 100.55 |
| R040 #21 | 2 → 2 | Plain → neighbor | 0 → 0 | 1209.32 / 720.19 |
| R040 #85 | 1 → 2 | Trill → trill | 0 → 0 | 613.35 / 1780.97 |

The family names summarize the sign classes. Class zero can still indicate activity in the detector. A closed scalar line uses the same memory class as a turn. Joint time runs from the later fresh onset to the first release of the divided principal. Final time is the last press of that principal. The checks use integer tempo units and reconstruct the smallest admissible shift independently from the interval, neighboring support, early chord and original strikes. They also require the original held root, support assignment, all earlier presses, all lower commitments and decoded clock.

## Did memory receive the right part?

The observer captured the actual descriptor passed to the written archive and the family added after the movement. On all eight readings these matched the part independently identified from the replaced physical press, its returned pitch sequence, the hearing and the ledger. A copy of memory taken immediately before the update produced the exact next `choice20.signs` vector at the reader's stored precision when given the captured pair and next descriptors.

Replacing the family with zero changed all eight sign vectors. Using the earlier rank and family changed six, exactly those where the family had changed. Substituting either other rank while keeping the family changed **none** of those immediate sign vectors. The archive groups descriptors into coarse contexts. A matching next probability vector alone cannot prove which part entered memory. This comparison holds the next descriptors fixed and does not estimate longer-term musical influence.

## Refusals and isolation

* On R038 #40 a private observer split one actual moving line between two active tracks while preserving every observed key and time. The reader declined the ambiguous gesture and returned the exact corrected R039 MIDI and fingers. The four internal passes are one request. Removing all strikes or observed attacks also made the observer abstain.
* Both `reader.verified41` and `reader.performance` rejected all 112 altered copies with the expected `ValueError`. The fourteen changes per reading include an empty trajectory list or object, hearing, memory, ledger movement, assignments and route evidence. Mutating a derived voice annotation did not poison the subsequently regenerated ledger.
* Five plain replays after an ambiguous solve, mixed seeds, study requests and a rejected option kept identical MIDI, voice traces and evidence. The explicit R038 #16 request at slot 5 still played the original R038 study MIDI. Slot 0 declined and kept the corrected ordinary reading. No R041 gesture entered either explicit study.

Run from the project root with the existing local R039 and R040 captures and the sealed archive and directory present.

```sh
.venv/bin/python -IB pretrain/round041/guard/check.py local/round041/player-724c04d7e33e
```

These are selected regression cases. No fresh R041 exercise, listening judgment or concurrent call entered the audit.
