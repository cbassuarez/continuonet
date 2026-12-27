# Earlier support for a silent 763

[Plan](PLAN.md) · [Candidate](support54.py) · [Replay](results.json) · [Negative controls](guards.json) · [Earlier diagnosis](../arrival/README.md)

R045 case 22 has a delayed B4 in the uppermost part. Its entire recorded contribution to the approach is one stationary support. E4 has already departed by the time B4 enters. The neutral support can enter half a quarter into the approach, while E4 is still down. This restores the written group for **384.565 ms** over G2 and leaves the held F♯4 alone. The E4 diminution and its timing are unchanged.

The sole edit advances B4 on finger 5 from tick 43734 to tick 42720. Its release remains at 44980. Full support lasts until tick 43238 at 960 ticks per quarter. Moving B4 all the way to the beat fails the native continuous fingering test. The modest delay matters.

## Scope

Call `support54.apply(p)` on the verified, uncommitted ordinary whole reading. The caller must exclude streaming state, edits and previews. Judge a changed candidate before exporting a hand and retain the old candidate if any commitment check fails. Existing hand exports are returned unchanged. Outer wrappers can invoke an ordinary base for a later study. Apply the same base rule to its plain comparison. This development replay calls the module directly on sealed R053 results without modifying the archive.

* Require a 763 to 853 transition whose written bass and exact three upper keys never sound together on the approach. Consider the first explicitly identified, isolated stationary support in a previously silent part. Exclude the reserved seventh, another moving attack, a missing or contested attribution, and transfers.
* Try the latest half-pulse grid point at or before one fifth of the approach, then the one-fifth tick. Require at least 150 ms continuous full support including that tick. These are design thresholds.
* Preserve every other action, release, pitch, rank, finger, transfer and tempo. Recheck decoded MIDI, keyboard, native score validation, MR09 joins, seventh coverage, physical directions, voices, measured history and the performance ledger. Rebuild events, heard strikes, positions, physical observations, movement, approach evidence and MIDI digests. Save the original MIDI digest and earlier local observation in `round024.support54`. No choices are redrawn.

Case 95's late E5 follows A5 in the same moving part. Its sole neutral support, A4, has entered already. Case 50's 62.336 ms landing involves two moving parts with disputed attribution. Both are left alone. This intervention addresses only zero-overlap approaches. It leaves short overlaps, weak landings and the simple-sixth controls outside the rule.

## Development checks

The 96 earlier R045 transfer and 32 R053 fresh inputs reproduced all original R053 MIDI hashes. Only case 22 exposed a qualifying support. All 127 unchanged readings retained the same object. All 128 preserved their original input, and a second application made no changes. No assignment or exact motion remained unresolved.

| Longest complete window over 288 retained-seventh pairs | Original | Candidate |
|---|---:|---:|
| Approach never complete | 2 | 1 |
| Approach below 80 ms, including zero | 4 | 3 |
| Landing below 80 ms | 1 | 1 |

Every landing retained its exact overlap. In case 22, the native hand export exactly matched all 191 revised contacts with zero further edits and no pause. An earlier hand already exported with `continuation={}` stayed untouched. Eleven synthetic branch probes excluded uncertain or protected cases. The native verifier rejected all five subsequent mutations of action, finger, trajectory, voice or trace evidence.

## Replay

Run from the repository root. The scripts use the [pinned native loader](../arrival/capture.py) and the existing ordinary-input fingerprints. Case and slot numbering starts at zero. Each row of `tests` in the replay gives approach slot, longest continuous full approach in milliseconds before and after, then the same pair for its landing. The physical pair counts missing assignments and unresolved exact motions. Separate requested turns from the earlier diagnosis are excluded.

```sh
.venv/bin/python -IB pretrain/round054/support/replay.py
.venv/bin/python -IB pretrain/round054/support/guard.py
```

These are exposed development examples. One feasible change offers no independent rate estimate, historical timing claim, listener judgment or evidence that a longer sonority always sounds better.
