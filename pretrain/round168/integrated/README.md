# Literal fifths and releases after integration

I checked the sealed R172 reader `2959a823069b` against its sealed R167 parent `d1a9a0eaa674` through the ordinary local worker and the verified output. The checked R168 source in R172 matches the original payload exactly. I made no changes to the reader, training, release or prior study data. This audit contains no browser runs and no examples from the musician.

**The structural repair survives integration.** Across 528 paired requests, the same 527 played at their requested seeds. The remaining request was refused by both readers. R172 removed all 64 structural substitutes on an unmarked third-degree bass and preserved all 817 explicitly figured spans in the issued right hand. A correctly named grip can still leave a weak or incomplete chord in the hand.

| Requests from the R168 exercises | Played in both | Substituted sixths R167 → R172 | Changed issued schedules | Verified R172 contacts |
|---|---:|---:|---:|---:|
| Fresh | 128 / 128 | 29 → 0 | 34 | 6,608 |
| Explicit 5/3, sixths and changes | 96 / 96 | 0 → 0 | 6 | 4,418 |
| Sixth at the matched 5/3 seed | 16 / 16 | 0 → 0 | 0 | 829 |
| Retained sevenths and registers | 127 / 128 | 0 → 0 | 2 | 4,643 |
| Literal and explicit together | 32 / 32 | 12 → 0 | 14 | 1,774 |
| Development repeat | 128 / 128 | 23 → 0 | 25 | 5,953 |

These are settings of existing exercises. A performance seed, transposition or figure variant is not a new independent work. The matched set changes only the written 5/3 to a sixth for the original sixteen 5/3 settings. This comparison measures realized contacts, with no listening preference or external audio claim.

## What the hand played

The 128 fresh third-degree slots contain **zero** substituted sixths, down from 29. The prolonged sixth without a fifth fell from 22 cases to zero at the half-span threshold. Across those hosts the right hand sounded the fifth for 259.727 s versus 190.986 s before. The sixth without a fifth fell from 75.483 s to 3.943 s. Nineteen fresh hosts gained a fifth and one lost it. Sixteen still have no sounding fifth, including seven guides explicitly reduced to two pitch classes. All 128 kept the same guide as the earlier isolated R168 repair. Eight MIDI files differ from that isolated trial. Five of the 34 changed R167 schedules had no preceding substitution.

The explicit samples give the distinction directly.

| Figure | Correct structural interval | Interval sounded | Present for at least half the span |
|---|---:|---:|---:|
| 5/3, fifth | 16/16 | 16/16 | 14/16 |
| 6, sixth | 16/16 | 16/16 | 15/16 |
| 6/3, sixth | 16/16 | 16/16 | 14/16 |
| Matched 6 at the same 5/3 seed, sixth | 16/16 | 16/16 | 16/16 |

Every 5/3 produced a third and fifth. One touched a sixth for 101 ms as a passing tone. Every matched sixth carried an actual sixth and no structural fifth. The two matched sixths with a moving fifth had a combined 363 ms of fifth contact. The isolated and integrated **guide** paths for all 96 controls match.

## Releases and holds

Six of the 96 explicit controls changed their issued gestures. The written bass, lower fingers, closing grips, registrations, elapsed clock and pitches sounding across every slot boundary all remain intact on these pairs. Of 3,671 right attacks shared at the same tick and pitch, twelve released at different ticks, eleven later and one earlier. Twelve attack identities were removed and twelve introduced. Only the `low-53` target span itself changed in the measured interval totals. Its first D5 held 472 ms longer. A second D5 became a short E-flat5 before returning to D5. Total D5 presence rose by 49 ms, F5 stayed at 2,456 ms, and no sixth entered. In `stairs-63` the middle C started earlier in the preceding span with the same release and finger over the boundary.

On fresh the 34 changed schedules include 28 with different clocks. Among the 5,135 comparable right attacks, 116 changed release tick and another 211 retained their tick but ended at a different elapsed time. There were 26 lost and 14 gained upper pitches across individual slot boundaries, counting multiplicity. The left-hand or assigned finger list changed on 18 fresh requests. All written bass lines and join obligations were preserved across the full audit. The 24,225 R172 issued contacts passed key and finger verification. All 49 cases with a required prepared fourth held the same key to the resolution and moved on time. The 39 retained seventh obligations passed native verification. These panels contain no new reduced fourth route, so they establish preservation and do not separately establish that an infeasible preparation can be rescued.

The audit reconstructs the worker cut before evaluating elapsed pitch windows. Six fresh statements on each reader required the native join to make a fresh finger assignment after cropping. Five such cases overlap and the sixth changes from `weave-13` to `stairs-15`. In every case the issued witness verified. Scoring the cropped assignment alone would have counted a failure in error.

## Cases to keep visible

- **Fresh `stairs-15`** at seed 1376175, C minor, organ, full ornaments. Over E-flat3 for eight quarters, the old guide includes C but the hand never played it. It did play B-flat for 739 ms among seven upper contacts. The new guide restores B-flat, yet only a single G sounds for 3.892 of 4.076 s. The result matches the isolated R168 host. This is a reduction in figuration and fifth coverage even though the structural substitution is fixed.
- **Development `turn-3`** at 1374067 also loses an actual 374 ms fifth while correcting a guide with a silent sixth. Six upper contacts survive versus seven.
- **Held control `seventh-d-7`** at 1379123 receives the same single-try coverage refusal on both readers. No new refusal was found.

## Recheck

Run from the workspace root. These processes use the sealed zip checks, original exercise generator and local worker without starting a server.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for v in 167 172
do
  .venv/bin/python -IB pretrain/round168/integrated/capture.py "$v"
done
.venv/bin/python -IB pretrain/round168/integrated/compare.py
.venv/bin/python -IB pretrain/round168/integrated/releases.py
.venv/bin/python -IB pretrain/round168/integrated/check.py
```

[Results](results.json) contain the sealed archive, input and capture digests and panel outcomes. [Releases](releases.json) gives tick and elapsed differences and same-seed interval durations. [Checks](checks.json) covers all issued spans. Time is measured from the native tempo map in milliseconds, merging simultaneous pitches of the same role and clipping to each written span. The per-control release arrays give onset tick, pitch, track, earlier reader's end tick, later reader's end tick and change in elapsed duration in milliseconds. The script also compares to the existing isolated records in `local/round168`. All newly produced detailed traces remain in `local/round168/integrated`.
