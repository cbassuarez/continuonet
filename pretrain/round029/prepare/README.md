# One earlier fingering for the same return

[Plan](PLAN.md) · [Frozen inputs](frozen.json) · [Exercises](cases.json) · [Runtime](prepare29.py) · [Contact audit](results.json) · [Replay checks](replay.json)

**Keep this out of the default reader.** The prospective planner recovered all three earlier examples exactly. It improved zero of 192 new requests. The decision rule required gains in at least two new designs. These are original keyboard exercises and physical simulations. Nothing was trained or shipped.

## Fresh exercises

The same numbers apply to both arms. Each row covers two instruments and both qualities of the local fifth. The stricter measure requires every written return, including the one before the finish.

| Design | Meter | Clean joins with 80 ms per side | Complete takes of 24 | Takes reaching the preparation search |
|---|---|---:|---:|---:|
| G minor | 6/8 | 46/72 | 8 | 0 |
| C minor | 4/4 | 29/48 | 11 | 0 |
| E minor | 3/4 | 48/72 | 9 | 3 |
| D minor | 6/8 | 30/48 | 11 | 0 |
| A minor | 4/4 | 15/48 | 5 | 2 |
| F minor | 3/4 | 68/72 | 21 | 0 |
| B minor | 2/2 | 49/72 | 13 | 0 |
| C minor | 6/8 | 38/48 | 14 | 0 |
| **All** | | **323/480** | **92/192** | **5** |

All 192 requests played. The ordinary ground planner selected 89 repairs and left 77 requests with unresolved arrivals. Its 206 refusal records on those 77 requests include 193 earlier-action or left-hand differences, five incomplete arrivals and eight earlier-finger conflicts. Proposals within a request are dependent. In particular, the combined action guard does not isolate which hand caused a difference. A better next test would separate earlier releases from later left-hand changes and pin the relevant gates during generation.

Of ten requests that encountered an earlier-finger refusal, five succeeded on a later ordinary proposal. Those never entered the preparation search. The remaining five reached it with eight offers. Six offers would change the transfer map and two lacked a dual assignment. Four requests therefore stopped at the transfer check and one at the dual check. The small number of eligible exercises limits any inference about the underlying population.

The original motion, common key, third and duration tests passed at 352/480 joins and all the way through 115/192 takes. Adding the 80 ms simultaneous-grip condition reduced those counts to 323 and 92. All new takes together had 16,267 upper contacts, 159 transfers and 357 approaches with more than three upper contacts. Both arms had the same counts. A separate unmodified reader call matched the full evidence fingerprint for every one of the 192 fresh requests. Seven bypass or no-target controls also matched. Two unsupported clock and lead requests returned the same errors before planning. A forced exception restored the native guard. The controls use the same caller exclusions described below.

## Development regressions

| Panel | Played | Clean joins with 80 ms per side | Complete takes | Approaches above three upper contacts |
|---|---:|---:|---:|---:|
| Prior pilot | 16/16 | 39 → 39 | 10 → 10 | 30 → 30 |
| Prior tests | 95/96 | 150 → 154 | 45 → 47 | 176 → 174 |
| First complete major request | 1/1 | 2 → 3 | 0 → 1 | 1 → 0 |

The same test 52 failed the committed-motion check in both arms. Of the seven other earlier-finger test fallbacks, tests 24, 36, 37 and 88 stayed unchanged after a transfer mismatch. Test 86 had no dual assignment. Every changed take matched the earlier strict proposal's MIDI digest. The rejected original preparation, unchanged transfers, independent verifier and altered-evidence controls passed on all three selected takes.

| Request | Right-hand finger preparation, tick and MIDI key | Upper contacts | Shorter simultaneous run per statement in ms | Other effects |
|---|---|---:|---|---|
| Test 25, F minor, v, harpsichord | 2712 key 63, 3→1 | 74 → 72 | 288, 323, 203 | No extra positions withheld. Appended finish played differently. |
| Test 95, A minor, v, organ | 10650 key 77, 5→3 | 65 → 63 | 508, 1305, 1494 | Withdrew positions 8 and 13. No appended finish. |
| Whole 470812, C minor, V, harpsichord | 10560 key 77, 4→5 and 11015 key 80, 5→4 | 75 → 66 | 176, 1026, 793 | Withdrew positions 6 and 10. Same appended finish. |

The three changes gained five supported joins without losing a previous 80 ms pass. Every changed approach kept the exact bass and the same crossing key through both complete chords for at least 150 ms per side. The density cost is material. Across the nine approaches, seven originally had additional upper notes beyond the grip and only four retained them. Seed 470812 ended with only three upper contacts on each approach. Minimum right-hand travel margins stayed at 0.293 and 0.052 ms on the two tests and rose from 0.370 to 3.120 ms for 470812. These are margins above software constraints. They are insufficient evidence of physical comfort or more elaborate ornamentation.

## Scope and safety

This is a pre-performance intervention. The exercise must be complete and no part of the result may have been played, scheduled or promised to an earlier job. It has no interface for changing a running performance. The caller retains the original lock and all study guards. The implementation recognizes the R028 repeated retained-seventh pairing, including the corresponding approach before an appended finish.

In a caller that opts in before planning, replace the single existing ground call as follows. Keep the normal placement of the call immediately after the two earlier planning steps. Here `independent` has the R028 meaning and must also exclude explicit clock, lead, ninth and any new independent studies. The auxiliary controls exercise the caller guard and R028’s existing rejections. R028 rejects a directly supplied clock or modified lead before ground planning.

```python
if independent and not marked:
    if uncommitted and opt_in and study is None:
        p = prepare29.plan(p, packet, respond)
    else:
        p = ground28.plan(p, packet, respond)
```

The later `hand28.plan` must use its original guard with one extra exclusion, `not p['round022'].get('prepare29', {}).get('selected')`. A selected result already carries both hands' verified assignments. Keep ordinary omission merging and evidence binding in place. The proposal evidence is available at `round024.prepare29` after the normal reader finalization. No extra generator call, archive edit, worker change or public flag is required by the experiment.

The wrapper observes only a specific refusal from the native guard and restores the guard even on exceptions. A successful native plan always wins. If every ordinary offer fails, the wrapper examines eligible proposals in their original order, at most three. It cannot obtain an extra ornament draw or retry another seed. The chosen proposal can inherit the ordinary planner's withdrawal of optional ornament positions, which the trace records explicitly.

The adjustable interval begins one bass event before the first faulty approach. Only an untransferred right-hand attack starting inside that interval can prepare a different finger. A transfer retains both fingers and both times throughout the performance. The unchanged continuation must work with precisely this preparation and every other original finger. The new continuation must pass the native guard again with the preparation committed. The solver minimizes preparation edits, then later finger edits relative to the proposed suffix, then pair cost. It keeps the scoring and key physics of the existing contact graph. The search stops after 100,000 choices or 4,096 frontier states on any offer.

The independent audit decodes the planned performance. It checks the complete written bass, figure coverage, assignments, transfer map, prefix including full releases, literal ranked motions and the actual struck third. It takes the longest simultaneous interval of the written bass and three upper keys on each side under one crossing key. A complete take needs at least 80 ms on both sides of every join. The proposed fingering must also fail the unmodified earlier-finger check when the old preparation is restored. Tampering with the chosen preparation in the trace must invalidate the verified result.

## Reproduction

Use the local sealed R028 reader and retained MIDI digests named in [the freeze](frozen.json). Run serially from the repository root. Local replay records belong in the ignored directory `local/round029/prepare`. The audit expects those trusted native Python records from the same run.

```sh
.venv/bin/python -IB pretrain/round029/prepare/bench.py
.venv/bin/python -IB pretrain/round029/prepare/audit.py
.venv/bin/python -IB pretrain/round029/prepare/replay.py
```

[The exercise generator](cases.py) checks the pitch intervals and durations of each new design against the other designs and R028's exercise panel. The eight designs carry 48 assigned seeds and 192 crossed requests. Each seed is shared by both third choices and instruments. Variants within one design are related observations. The pilot, original tests and the first matched major seed are development checks. They include the refusals used to design the search in [the retrospective study](../../round028/anticipation/README.md). No gate was tuned on the new results. The measurements apply to native keyboard contacts. They say nothing about listener preference or comfort at a physical instrument.
