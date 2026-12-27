# R044 backward reservation guard

[Plan](PLAN.md) · [Direction tests](c54b40fc27ad-directions.json) · [Strict regression](c54b40fc27ad-replay.json) · [Two differences](c54b40fc27ad-changes.json) · [Cancellation](c54b40fc27ad-isolation.json)

The installed reader **c54b40fc27ad** retained all **14 original directed motions** and delivered all **10 seventh joins** in four selected repairs. Both whole-score entry points gave the same MIDI, raw assignments, registration, timing, obligations and memory decision. Requested transport also retained the complete native assignments. This is a diagnostic replay of exposed examples.

## Four repairs

The original R042 physical marks are the reference for the outgoing directions. R043 supplied a seventh-correct plan to compare for regressions. The checker reads every original internal, turnaround and ending mark, including marks outside the backward retry's scope. It requires identical rank, absolute pitch and register in the grips, one literal upper release and one new attack exactly at the original beat, plus the original cadence level. The seventh check independently inspects the crossing key, exact motion of the moving ranks, at least one fifth duration coverage on each side, both bass attacks and the intended third quality at the one-fifth probe.

| Transfer index | Original motions retained | Newly restored | R043 clock and lower assignments |
| --- | ---: | --- | --- |
| 74 | 4/4 | Terminal C♯5→D5 at tick 19200 | Exact |
| 90 | 3/3 | Terminal G♯4→A4 at 28800 | Exact |
| 92 | 3/3 | G♯4→A4 at 9600, 19200 and 28800 | Exact |
| 72 | 4/4 | Turnaround C♯5→D5 at 9600 | Changed |

The last two rows replace conflicting R043 substitute motions. Case 92 had a descending motion at the first return and 72 had moved the ascending motion down an octave. Six of the fourteen original pairs changed at least one attacking finger. In 74 the leading tone is attacked by finger 5, transferred to 4 on ticks 18695–18744, then released by 4 as 5 attacks the tonic. The direction table records attack fingers. The isolation record includes this transfer separately.

Transfer controls 73, 75, 91 and 95 retained their exact R043 MIDI and fingering records, including ten seventh joins. The numerical results concern keyboard and movement verification. Changes to unplayed events can precede the repaired motion, and no listener judgment is inferred.

## Strict regression and its two differences

**49 of 51 requests matched** the entire R043 snapshot. This includes all 13 explicit, projected, preview or measured-recall versions of case 74. The two streamed pairs preserved four retained sevenths and three cross-cut obligations. Seven already successful readings and the earlier reserve example 420117 matched. All six measured-history examples ending on 320060, 320085 and 427025, plus both 25133 controls, retained the same 24 job outputs. The check includes the three earlier cue contrasts, the full timeline reconstructed after pruning, committed states, source and retained fingers, and recorded decisions.

Two additional R043 seventh repairs violated the original exact-match test. The follow-up observed the original plan and the prior proposal inside the installed solve, verified the original MIDI and prior MIDI and assignment digests, and checked each restored rank, release and attack. Both retained all original marked motions, both seventh joins, clock and lower assignments. These remain changes to the strict baseline.

| Seed | Restored C♯5→D5 | All attacks R043 → R044 | Omission indices R043 → R044 |
| --- | --- | ---: | --- |
| 420113 | First return, replacing the lower octave | 112 → 104 | 15 → 15 |
| 420130 | First return and ending | 109 → 111 | 6, 11, 14 → 6, 14 |

Neither request specified an omission. Their change counts are reported separately from the four prespecified direction cases.

## Isolation

The test interrupted the case 74 retry at slot 18 with the planner's hooks installed. Another caller entered an explicit study under the same reader lock. It matched the earlier reference and the later serial study. A subsequent ordinary replay matched the original installed result. Forcing all four backward comparisons to fail returned the original uncorrected plan marked unresolved for a standalone request and declined the transport request. Editing the stored backward direction invalidated the evidence.

## Reproduction

Run from the repository root with the earlier local R042 and R043 controls and both extracted players. The strict replay deliberately reports an assertion on this seal for the two differences. The next command independently verifies their causes and checks the exact count and identity of the original discrepancies. The scripts use a single Python process at a time. The isolation test uses two synchronized callers.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round044/guard
P=local/round044/player-c54b40fc27ad
.venv/bin/python -IB "$D/inputs.py"
.venv/bin/python -IB "$D/audit.py" "$P"
.venv/bin/python -IB "$D/replay.py" "$P" || .venv/bin/python -IB "$D/changed.py" "$P"
.venv/bin/python -IB "$D/isolation.py" "$P"
```
