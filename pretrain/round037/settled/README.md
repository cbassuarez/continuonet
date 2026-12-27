# An answer after the third

**46 of 76 repaired arrivals allowed a delayed neighbor under the sealed player's finger checks.** A stricter follow-up requiring the adjacent finger in the direction of the pitch left 42 arrivals in 31 requests. All these figures are for single insertions into otherwise fixed schedules. They measure how much room the existing grips leave. They cannot establish how often the player should use that room.

[Plan](PLAN.md) · [Native checks](check.py) · [Results](results.json) · [Finger-order sensitivity](directions.json)

| Subset | Repaired arrivals | At least one legal option | Adjacent finger in pitch direction |
|---|---:|---:|---:|
| Already exposed exercises | 40 | 22 | 22 |
| Fresh exercises | 36 | 24 | 20 |
| Harpsichord | 44 | 26 | 23 |
| Organ | 32 | 20 | 19 |
| Major arrival | 33 | 18 | 14 |
| Minor arrival | 43 | 28 | 28 |
| Previously marked in R034 | 62 | 37 | 33 |
| Previously plain in R034 | 14 | 9 | 9 |

## What moved

We replayed the sealed R036 reader once for each of 45 changed requests, matching source MIDI, clock and fingering digests. For each originally faulty join we started from that untouched result. A common key remained held across the bass change. Both other voices sounded at the first fifth of the arrival. A single fresh finger could lift only after that point, at least 32% into the chord and at least 180 ms after the later fresh attack, subject to tick rounding. The neighbor sounded for 108 ms between two 14 ms gaps. The first principal returned with its original finger for at least 170 ms. Every earlier and later contact, finger, transfer, bass and timing outside that note stayed unchanged.

The predeclared order favored leaving the third intact. The fifth allowed a neighbor at 28 arrivals, the third at 32, and both at 14. The first legal choices sent the neighbor in 230–588 ms after the bass, median 419 ms. These timings reflect an editorial design. No probability or historical preference was fitted. The local detector counts every pitch outside the written grip, including these brief dissonances.

## Where it stopped

Seventeen positions already had a line commitment and were left alone. Of the 236 directions tested at the remaining 59 positions, 85 passed, 73 lacked a fixed fingering, 32 conflicted with the spelling or occupied harmony, 28 lacked a legal diatonic step, 15 lacked room for the return and three had a transfer on the proposed host. Each passing change was re-encoded and decoded. The checks covered MR06, MR09, contact geometry, the original fourth and seventh obligations where applicable, the written figures, the literal carried key and all marked returns. Four deliberate corruptions per accepted change triggered the expected local refusal for an omission, damaged tie, displaced original finger or early release.

The native contact model permits some finger-order reversals during detached motion. [A post hoc recount](directions.py) found 72 of 85 routes with the expected adjacent finger. Of 46 first choices, 38 already qualified and four more sites had another qualifying route. This conservative screen neither measures comfort nor treats a passed finger check as performance evidence.

## Reproduce

From the repository root with the R036 archive and extracted player, R036 replay and local activity measurements available, run

```sh
.venv/bin/python -IB pretrain/round037/settled/check.py
.venv/bin/python -IB pretrain/round037/settled/directions.py
```

The first command runs one process and writes each recipe, refusal and source hash to `local/round037/settled/trials.json`. Each route records absolute ticks at 960 PPQ and the two finger numbers. In the two panels, three cases also admit a different intervention in the [native invitation study](../results.json). These are exposed 88 slot 4, fresh 19 slot 13 and fresh 25 slot 4. Only the first two were previously marked. Each isolated first choice uses an adjacent finger in pitch order.

The scratch records exist solely to test the physical schedule. Their source planning history and seal describe the original take. The study never exports a replacement player record and never feeds the hypothetical gesture back to the model. Simultaneous changes, rendering, listening and new live decisions remain untested here. The 76 positions contain dependent repetitions and were selected for prior faults. In particular the major and minor results cannot support a comparison of historical ornament frequency.
