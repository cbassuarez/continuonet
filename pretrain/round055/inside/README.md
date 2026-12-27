# A retained seventh before the written tonic

[Plan](PLAN.md) · [Installer](install.py) · [Rule](inside55.py) · [Paired results](results.json) · [Grammar controls](grammar.json)

The frozen R054 reader recognizes a seventh before a separate finish. The same final tonic inside the main text has a nonzero local position, so that boundary falls outside the R028 rule. R023 separately labels the continuation `direct-tonic`. That label remains appropriate. A written obligation to hold the upper fifth can be enforced without calling the whole phrase a half cadence.

## Result on the fresh R054 trials

Only trials 14 and 15 of 24 ordinary readings change. Both now sound A4 through tick 19200 over B♭2→A2, with the other upper voices resolving by the written steps, followed by the original C♯4→D4 rank at 23040. Finger 5 holds A4 from 18940 on harpsichord and 18943 on organ to 26822. Both keep the bass, clock and all earlier attacks and fingers. On organ the new preparation releases three earlier right-hand keys together at 15199. The first development version of the rule replaced the organ's leading tone with E4→D4. Requiring the original motions in the R028 proof lets the existing R044 planner retain the leading tone.

The same-text C-minor variants hold a literal G over A♭2→G2 on both instruments. They arrive on G–B–D or G–B♭–D according to the written third. Both major-fifth readings retain B4→C5. Their earlier right-hand attack plans change on the full, still-uncommitted realization. The separate-finish readings retain the original R054 schedules exactly.

## Coverage and limits

All 214 calls per arm played. These groups reuse designs, requests and seeds. They measure engineering behavior, with no claim of 214 independent examples. A miss means that the written 763→853 lacks its exact held register, directed lines or required coverage, even if the old reader never marked it. Every call passed the keyboard and transfer verifier, performance ledger, MR09 and physical motion checks. No new miss or loss of an already played directed mark was observed. Lower-hand contacts and tempo maps remained exact.

| Group | Calls | Written joins | R054 misses | Patched misses |
|---|---:|---:|---:|---:|
| All trial singles | 24 | 6 | 2 | 0 |
| Same text, V/v in D, C and G minor | 12 | 12 | 11 | 0 |
| Same text twice | 12 | 24 | 18 | 0 |
| Next eight seeds in D and C minor | 64 | 64 | 41 | 0 |
| Separate finish, one and two passes | 24 | 36 | 0 | 0 |
| Preview and continued responses | 24 | 24 | 0 | 0 |
| Solitary fifth without tonic | 12 | 12 | 4 | 4 |
| Options including deliberate bypasses | 28 | 28 | 27 | 12 |
| Additional forced closing or roll modes | 14 | 14 | 14 | 0 |

* The four terminal G-minor misses already occur when the tonic is removed entirely from trial designs 20 and 21. The patch leaves that route untouched. The other twelve residual misses are the deliberate pass, reference and anticipation-off controls. All existing split and return schedules and hand digests match.
* In the 64-seed group, 21 earlier right-hand schedules change. Six change earlier strikes and 18 change the combined attack/pitch/finger signature. Five optional R054 gestures decline after repair, three previously declined gestures play. At the design seeds one optional gesture drops out in each of the same-text one-pass and two-pass groups. Explicitly forced trial modes preserve their delivery status.
* An initial recognition rule reintroduced the obligation during hand export after the caller declined it. In the final version, a completed trace must have admitted the new site. The 12 additional whole-hand export comparisons under pass, reference and anticipation off all reproduce the original MIDI and token digests.
* The rule requires a contiguous explicit mandatory 763→853 pair on the home fifth in minor and an ordinary root-position tonic ending that statement in the same text. It accepts a fourth up or fifth down to that tonic and rejects missing names and inferred bass. Sixteen grammar negatives pass. Across 72 behavior and 42 trials scores, only the two intended trial singles gain a written site. A later ornament replay can relabel the clause `marked`. The report tests the sounded obligation separately.

## Reproduce

Run from the repository root. The installer validates the pinned R054 archive and expands a private copy in `local/round055/inside/final`. To stage the change in a build, use `install.apply(player, edit)` on an unsealed copy, with an exact single-replacement `edit(path, old, new)` function. The checks use the earlier player and a private staging copy exclusively.

```sh
d=pretrain/round055/inside
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -IB "$d/install.py"
.venv/bin/python -IB "$d/grammar.py"
for side in old final; do
  .venv/bin/python -IB "$d/overrides.py" "$side"
  .venv/bin/python -IB "$d/run.py" "$side"
done
.venv/bin/python -IB "$d/report.py"
```
