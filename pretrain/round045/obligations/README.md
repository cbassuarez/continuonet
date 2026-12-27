# Why the six R044 readings remained unresolved

**A private replay recovered all six readings while retaining all 11 original marked motions and completing all 17 written seventh joins.** All 34 newly performed ornament landings reached their assigned key and rank on time. This is a diagnostic on three exposed D minor bass designs, two seeds and two instruments. The design used the failures during development. There is no independent transfer, listener test or model change.

[Plan](PLAN.md) · [Original six](inspection.json) · [Final replay](bound.json)

## Where the native search stopped

* In 10, 14, 41, 44 and 47, R044 found a seventh solution that lost a directed motion. It then calculated the required preceding 763 backwards. The incoming D4–A4 fifth would rise in parallel to G4–D5. The sampled graph gave that edge positive weight, but the full counterpoint check correctly rejected it. R044 started its correction at the 763, one grip too late. Cases 10 and 14 also failed earlier attempts to keep the original clock and lower hand because of the coverage check.
* In 77, the first reading lost the held root. The reservation recovered the hold but lost the minor third at the required early instant. On a 480-tick arrival the check occurs at tick 96. Rejected attempts brought the third in at offsets 105 or 120. The original arrival appears in [the diagnostic counts](inspection.json). The exact first rejected contacts per failure type are kept under the ignored local folder.
* In 41, changing just the preceding inversion would break an earlier ornament. Slot 10 already bound rank 0 to MIDI 62 on 11. When given the new grip one step earlier, slot 10 avoided this bind. Adaptive preparation at 11 then selected the conflicting old grip again. The [slot trace](follow.json) shows both decisions.

## What worked and what it cost

The private trial kept the native proposals, seeds, counterpoint veto, motion and key checks. While a backward reservation was active, it considered the preparation at two points, before choosing a gesture leading to it and again after the usual adaptive entry. Only an isolated incoming parallel allowed a different inversion. The search kept the pitch-class set and considered a single layer in order of shared keys, then least pitch movement. It checked legal edges, counterpoint, existing entries, carries, releases and marked motions. All five selected the same preparation change from [62, 65, 69] to [57, 62, 65].

Before the preceding gesture could bind a voice, the final trial also showed it the selected backward grip even when no inversion change was needed there. On a short reserved arrival the player added the third to its existing entry obligations before scheduling keys. In 77 this placed both thirds at the arrival. No notes, fingers or releases were edited after generation.

| R040 case | Local third | Joins | Earlier marks kept | Delivered binds | Clock and lower fingers exact | Attack change |
| ---: | --- | ---: | ---: | ---: | --- | ---: |
| 10 | Major | 3 | 2 | 5 | No | +2 |
| 14 | Major | 3 | 2 | 4 | No | −7 |
| 41 | Minor | 3 | 1 | 6 | Yes | −8 |
| 44 | Major | 3 | 3 | 7 | Yes | −3 |
| 47 | Minor | 3 | 2 | 5 | Yes | +4 |
| 77 | Minor | 2 | 1 | 7 | Yes | −7 |

R044 had missed 12 of those 17 joins. All six retained the same bass pitches, tracks and attack ticks. Total contacts fell from 755 to 736. Every reading changed at least one full assignment before the first missed join. Only 44 and 77 retained all earlier attacks at the same ticks. Case 41 moved an automatically allocated omission from 11 to 16. No explicit omission was requested.

## Controls and limits

* [One step](TRIAL.md) repaired five of six under native checks. [Earlier only](EARLY.md) repaired none of the five parallel cases. These are separate counterfactuals on the original inputs.
* [Recheck after adaptive entry](VERIFY.md) passed the native tests on all six, yet [case 44](twice.json) delivered a promised D4 in rank 0 instead of rank 1 at slot 12. The attack was on time. The [final test](BOUND.md) prevents that late change by exposing the target to the preceding gesture. It tests every realized bind separately from the cadence checks. Each new solve may choose different ornaments from its discarded draft.
* The final comparison requires the same originally marked direction, rank, pitch pair and tick, with both the actual release and attack. Native verification checks MIDI, exact key and finger witnesses, the two moving lines, literal held root, early arrival third, lower root and all other reported resolutions. This does not measure listener preference or the duration of simultaneous support beyond the native tests.

**Recommendation.** Keep the current solve first. Consider this search only for unresolved whole readings before the first contact, with no prior token, projection, preview or explicit study. Limit inversion changes to active backward requests and a short-entry retry to an observed early-third failure. Retain caller-specified omissions and verify every already promised bind. Retry order, explicit-override isolation, unchanged successful readings and transfer to other keys require a separate integrated test before use. This experiment used in-process hooks around the original reader. It did not test a deployed fallback or change the archive.

## Reproduction

From the repository root with R044 c54b40fc27ad and its pinned diagnostic records present, run one process at a time.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round045/obligations
.venv/bin/python -IB "$D/inspect45.py"
.venv/bin/python -IB "$D/trial.py"
.venv/bin/python -IB "$D/early.py"
.venv/bin/python -IB "$D/follow.py"
.venv/bin/python -IB "$D/twice.py"
.venv/bin/python -IB "$D/bound.py"
```

Only the inspection and final commands are needed to verify the final table. The other four reproduce the diagnostic comparisons. All scripts use the original sealed files in place.
