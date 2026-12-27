# What actually touches at the retained seventh?

**The crossing key lasts at least 119.79 ms before the bass change and 95.48 ms after it at all 240 joins.** The two extremely short values describe the time *all four exact keys overlap with that particular contact* on the approach. In both, another strike on the seventh already completed a longer chord. The amount of time the crossing key spends alone differs sharply.

[Scope](PLAN.md) · [Per-side distributions and 25 short cases](results.json) · [Contact measurement](support.py) · [Checks](summary.py)

## A turn and a crossing are different events

Each of the examples uses a written seventh, sixth and third above the approaching bass, then an octave, fifth and third above the destination bass. Times are milliseconds. “Earlier” requires another strike on the same seventh, the literal bass and both moving principals. “Crossing” requires the single uninterrupted contact that spans the bass change. “Alone” measures the time across the seam when that contact is the only depressed key on either hand, ending at any other contact.

| Case / slot | Earlier full grip | Crossing key before / after | Full grip with crossing key before / after | Alone |
|---|---:|---:|---:|---:|
| 72 / 8 | 168.996 | 188.921 / 654.685 | 2.952 / 576.259 | 5.166 |
| 75 / 18 | 306.277 | 192.433 / 781.261 | 1.469 / 692.555 | 104.296 |
| 92 / 8 | 210.586 | 234.600 / 805.488 | 48.952 / 784.407 | 17.549 |

At 72/8, A4 comes back from B♭4 at tick 8384. G4 lifts at 8388 and moves through F4 to E4. The gap between G4 release and E4 attack is 185.97 ms, but the longest gap on that passing path is 17.71 ms. D4 to C♯4 has a 141.69 ms gap. At 75/18 A4 returns at tick 17978, just two ticks before B♭2 lifts. G4 to E4 and D4 to C4 have gaps of 179.27 and 125.45 ms. The left hand starts the arrival 21.16 ms before the next upper attack. The crossing contact remains unbroken in all three examples.

## Coverage and gaps

All measurements use half-open contact intervals and the recorded tempo at 960 ticks per quarter. The held contact must be in the written register and satisfy start < join < release. A transfer on the depressed key preserves the contact. Thirty anchors have a recorded transfer. The same contact spans both entire events at 141 joins. These are physical key-down times. No sample decay, organ release, perceptual or stylistic threshold was measured.

| Exact key or contact | Minimum occupied fraction before / after | Median fraction before / after | Interrupted within event before / after |
|---|---:|---:|---:|
| Crossing seventh alone | 12.5% / 14.9% | 100% / 100% | 0 / 0 |
| Its pitch including other strikes | 23.9% / 29.3% | 100% / 100% | 37 / 8 |
| Third to third | 22.4% / 44.0% | 88.0% / 93.3% | 54 / 13 |
| Sixth to fifth | 23.8% / 20.9% | 88.0% / 90.4% | 42 / 23 |
| Written bass | 17.0% / 17.0% | 94.9% / 99.3% | 0 / 0 |

All moving principals clear the existing one-fifth total occupancy test. Three approaching thirds and ten approaching sixths have no *single* segment covering a fifth. The median gap from last departing principal release to first destination attack is 80.81 ms on the thirds and 120.99 ms on the sixths. Respectively 19 and 4 meet exactly, while 56 and 55 exceed 200 ms. Ornament motion can occupy those gaps. Ten marked single-step passing paths each have a unique intervening pitch in the expected register. Other unlabelled contacts are never assigned to a moving line by proximity.

## Which cases need attention?

* All 240 arrivals have at least 93.44 ms of continuous four-key overlap with the crossing key. The approach has 215 at or above the earlier 80 ms screen, 10 positive but shorter and 15 zero. Twenty-three of the 25 short cases have a marked turn on the seventh. Twenty of the 25 have an earlier complete grip of at least 80 ms. The 25 span 21 original joins and 4 in replacement performances.
* Five approaches never depress all four exact keys together, even allowing other strikes on the seventh. All five are on harpsichord. At 10/7 a late sixth and a long turn prevent an earlier full chord, then the bass lifts 137.08 ms before the crossing seventh. At 72/18 and 73/18 the bass lifts at 163 of 960 ticks, well before the third arrives at tick 723. At 88/18 and 89/18 the same bass length precedes the seventh arriving at ticks 731 and 723. Every one of these five still establishes the three upper keys together for at least 97 ms.
* The crossing key spends a median 9.66 ms alone across both hands. Twenty-one joins exceed 80 ms, of which **19 clear** the strict 80 ms four-key test. Twenty of these 21 are on harpsichord. Considering just the upper hand, the median is 23.82 ms. Earlier full support does not guarantee a connected approach.

## Why the reader accepts them

In the sealed R043 source, `r028/ground28.py:reserve` secures ranks, leave and carry for the seventh. `r022/cadence/policy.py:inspect` checks the third at one fifth of the arrival and sums moving-key durations. `r029/join29.py:complete` checks the exact crossing pitch and at least one fifth on each moving endpoint separately. None requires simultaneous bass and all three upper keys for a given duration. `play.py:130–144` initially gates bass from the donor independently, with a .94 floor on organ. The four 163-tick gates are consistent with a short fraction on harpsichord. The capture omits the donor and intermediate edits, so a particular shortening operation cannot be inferred.

Keep three readings separate when evaluating future changes. Measure the full exact pitch set with bass during the approach, the uninterrupted seventh and actual overlap with the destination grip, and how long that contact is left isolated at the seam. Retain the individual motion gaps, crediting an intervening step only where supported. This distinguishes a complete turn followed by a supported transition from a late-arriving chord or an early bass release. The 80 ms reference is a sensitivity check inherited from R043. It has no established status as an audibility or playability limit.

## Reproduction

From the repository root with the original local R043 capture and its independent inspection available, run in order.

```sh
.venv/bin/python -IB pretrain/round044/support/support.py
.venv/bin/python -IB pretrain/round044/support/summary.py
```

The first command verifies capture, plan and assignment fingerprints, then writes all 240 joins to `local/round044/support/joins.json`. The second checks tempo changes, zero-width and clipped intersections, two strikes and isolation, and verifies all 480 overlaps against R043 within 0.000001 ms. In the local file `line` uses the source degree names throughout, `segments` are tick pairs, and `lead`, `tail`, `gaps`, `total` and `longest` are milliseconds. Motion release and attack are signed milliseconds relative to the join. The same twelve designs recur across conditions. No new player was run.
