# When does a neighbor leave the chord?

**Keep the R038 clock for now.** A single step and return usually came later and lasted longer in these recordings. Repeated figures started earlier with much shorter auxiliary notes. The distinction matters for phrasing. None of the 36 settled figures had the exact R038 combination of an incoming held root and fresh third and fifth with both supports lasting through the return. No timing model or player change is justified.

[Plan](PLAN.md) · [Additional checks](SENSITIVITY.md) · [Aggregate measurements](results.json)

## What sounded

We measured all 175 existing ACoRD keyboard takes by seven musicians in five pieces. The [R025 source and alignment split](../../round025/pairs/README.md) gives 16,122 contiguous, exact bass intervals. Of 11,410 intervals with the bass and a qualifying upper chord down at one fifth, 36 passed the settled return test. The other 11,374 include unornamented intervals, ineligible lines and different gestures. They cannot serve as a clean negative class for intentional ornamentation.

A host must start between 60 ms before the bass and the earlier of 240 ms or one fifth after it. Require an exact return after a step of one or two semitones, at least 45 ms between attacks and 18 ms on each key. Adjacent gaps must lie between −75 ms overlap and 160 ms silence. Follow all attacks within two semitones of the host until the next bass. Reject competing links, unfinished local motion, low interference and duplicate windows. The MIDI has no explicit voice, hand or intent label. Upper here means a nonbass contact at least three semitones above the bass and at or above MIDI 48. Only 11 of the 31 single figures remained the highest line throughout.

Of 77 isolated contours, 30 lacked the original bass through 32 ms after the return attack and 11 more had already released the host by one fifth. The remaining 36 shared the early chord with at least one other upper contact. Thirteen kept two or more other upper contacts through return. One retained a root struck before the bass. Twenty-three used a host a third or fifth above the bass. Only one occurred on the last written preparation and none did so on the two evaluation works.

Medians below use each completed figure once. B runs from the bass attack to the next bass attack. Lift is the first host release relative to that bass onset. Return duration clips at the next bass. Percentages and milliseconds are separate medians.

| Figures | N | Sites | Musicians | Lift, % B | Lift, ms | First auxiliary, ms / % B | Final return, ms / % B |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single, works 001–003 | 15 | 14 | 4 | 50.2 | 429 | 190 / 25.2 | 165 / 18.0 |
| Single, work 004 | 11 | 8 | 4 | 60.2 | 615 | 318 / 26.6 | 193 / 16.9 |
| Single, work 005 | 5 | 5 | 1 | 46.9 | 348 | 189 / 26.0 | 145 / 23.0 |
| Repeated, works 001–003 | 5 | 4 | 3 | 31.6 | 318 | 84 / 8.4 | 266 / 38.7 |
| Repeated, works 004–005 | 0 | 0 | 0 | — | — | — | — |

* The 16 evaluation singles cover 13 written positions, 12 takes and four musicians. Five hosts anticipated the bass. Twelve moved a whole tone and four moved a semitone. The median host was 18 semitones above the bass and upper density was 4.63 attacks per second. Host release followed the later of the bass or last initial key by a median 445 ms. Measured against the **actual bass key duration**, the median lift, auxiliary and return were 48.9%, 24.7% and 18.3%.
* In 15/16 evaluation singles at least one pair of successive contacts overlapped. Eight overlapped into the auxiliary and eleven into the return. Only eight final returns lasted 170 ms. Enforcing the player's detached 14 ms gaps changes the available time. The recording evidence does not justify relaxing the physical guards.
* Across all 31 singles, 15 downbeats had median lift at 50.2% and 16 other beats at 56.7%. The two evaluation pieces supply distinct bar lengths of four and two quarters. Meter is confounded with the piece. Tightening both gap bounds to −50 through 100 ms leaves twelve singles with median lift 48.3%. Only two of the 31 had auxiliary duration at most 140 ms. The longer movements could be ordinary melodic divisions.
* A post hoc loose search found 19 evaluation windows containing at least two cycles. Requiring contiguous local attacks left 14. Attack spacing and release bounds left nine. Seven from two musicians had clear initial links and **all seven continued** into other nearby activity. In these fragments median lift was 28.8% of B, first and second auxiliaries lasted 123 and 77 ms, and the second cycle took 205 ms. Only three retained two supporting upper contacts through that cycle. These timings cannot identify the final return of a complete ornament.

## Can the earlier pieces predict the later ones?

The [R038 rule](../../round038/answer38.py) uses 32% of B with a minimum of 180 ms after the chord is in place, a 108 ms neighbor and two 14 ms gaps. We compared the continuous-time equivalent with training medians weighted equally by piece, then musician, then take, then occasion. The latter gave 50.20% and 161 ms. Both clocks use the same floors and gaps. The interval length is assumed scheduled. No estimate from future upper contacts enters the prediction. Each evaluation row below shows weighted mean absolute errors in ms. All examples remain in the errors even if there is no time to play the proposal.

| Piece | Timing | Lift | Auxiliary length | Return onset | Time available |
|---|---|---:|---:|---:|---:|
| 004 | R038 | 294 | 157 | 373 | 11/11 |
| 004 | Training median | 129 | 104 | 143 | 6/11 |
| 004 | Training median excluding the musician | 126 | 99 | 124 | 5/11 |
| 005 | R038 | 135 | 104 | 196 | 5/5 |
| 005 | Training median | 79 | 87 | 112 | 2/5 |
| 005 | Training median excluding the musician | 79 | 88 | 109 | 2/5 |

Time available requires the bass and **all** other early upper supports through the predicted return and 170 ms left until the observed host release or next bass, whichever comes first. This is a timing diagnostic. No candidate was fingered, rendered or tested on a new exercise panel. The median improved prediction but lost half the windows. A retrospective half-interval lift with quarter-interval auxiliary left only 5/16. Both evaluation works had been seen in prior research. The preregistered minimum of 30 training examples and ten spread over at least two musicians per evaluation piece failed. We stopped before a conditioned fit.

The next useful comparison would keep completed singles and repeated chains separate and condition the timing proposal on **already scheduled remaining support**. It needs fresh evidence for each contour, including genuinely sustained incoming roots. Timing alone cannot decide when to ornament a half close.

## Replay and attribution

From the repository root with the pinned private ACoRD archive and existing alignment cache, run

```sh
.venv/bin/python -IB pretrain/round040/phrasing/report.py
.venv/bin/python -IB pretrain/round040/phrasing/check.py
```

[measure.py](measure.py) computes releases and contacts in memory. [report.py](report.py) writes only aggregates. Arrays of timing statistics give the 25th, 50th and 75th percentiles. [check.py](check.py) tests competing keys, timing, bass release, interrupted repeats, report invariants and input digests.

[ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) supplies the aligned keyboard performances. Adaptations here comprise contour detection, timing and aggregate evaluation under [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). Retain [project attribution](../../../player/SOURCES.md). No source performance, score or extracted event sequence is distributed here.
