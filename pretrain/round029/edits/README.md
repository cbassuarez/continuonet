# Projection and the continued hand

**The Python bridge schedules the verified contacts accurately, but an unrelated edit can suppress the retained-seventh check.** This result applies to the generated bridge ec75a9ad on R029 seal 1d47a3183c3d. The test reads the site bridge through dev/sequence.py and captures each unmodified reader result. All trials use one attempt at the specified seed.

[Plan](PLAN.md) · [Cases](cases.py) · [Full results](1d47a3183c3d-ec75a9ad.json) · [Octave follow-up](1d47a3183c3d-ec75a9ad-octave.json)

## Two targeted regressions

The 763 to minor G examples in [the original panel](../../round028/stream/frozen.json) are indices 7 and 10. Each has an ordinary comparison and three finish-only directions, solo, tacet and unison. The direction is on bass index 4 after the four-note body. All three unedited finish controls, including the major control at index 3, pass.

* Seed 284708 loses the held seventh, third and sixth lines at event 7, tick 13440, with any of the three finish directions. The first job retains two rounds and discards the two preview notes. The edit affects zero retained slots. The underlying solver switches from reserve to ordinary before projection. The returned source itself reports the three faults. The second unison job is refused separately.
* Incoming seed 285711, following 284711, loses the held seventh at event 3, tick 5760, with solo or tacet on the later closing C. The unedited job uses reserve, while the edited job uses near. The incoming unison version is refused. Both solo reproductions also occur with the page's numeric meter 4.

These five faults are repeated probes of two seeds. None is a misalignment between the delivered notes and the returned hand. The generated bridge sends a projection whenever any hand direction or rest exists. In the sealed r029/join29.py, linked then skips collecting required sevenths and judge skips complete. A direction entirely outside an approach can therefore disable the protected path. A bounded correction would keep checks on unaffected retained slots, handle directly removed material separately and verify the projected notes again.

## Scope and controls

| Main set | Completed chains | Interpretation |
|---|---:|---|
| Regular three-job requests | 7 / 8 | One last source failed its own coverage check. |
| Matched controls, rests, solo, tacet, unison and half-slot solo | 10 / 12 | The two isolated octave entrances were refused by the hand verifier. |
| Finish-only cases | 10 / 12 | Two incoming octave endings refused. |
| Edits directly replacing an owed arrival | 0 / 3 | The solver declined all three, as permitted. |

Across 78 accepted jobs, 2,413 contacts and 16 exchanges passed the cumulative key and assignment checks. All 36 promised incoming pitches reached the correct guide rank at tick zero. Five other source-internal motions had their target explicitly edited away on the final bass. Those are direct conflicts, counted separately from the unrelated seventh losses. Rest and hand windows agreed with the accepted schedules. Maximum absolute discrepancy between bridge seconds and the reconstructed hand clock was under 8 × 10⁻¹⁵ seconds.

The [octave follow-up](octave.py) retains difficult placements and adds open endings. Four of fourteen chains completed, including three successive all-octave jobs and octave jobs with a final bare bass on each keyboard. Twenty jobs played in that follow-up. The largest timing discrepancy was under 2 × 10⁻¹⁵ seconds. This placement study followed the observed refusals and supplies no prevalence estimate.

## Reproduction

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round029/edits
P=local/round029/player-1d47a3183c3d
.venv/bin/python -IB "$D/run.py" "$P"
.venv/bin/python -IB "$D/octave.py" "$P"
```

The tests exercise the Python bridge directly. They do not drive a browser, run audio, trigger the page's retry policy or modify any sealed component. The reports include semantic failures and declined jobs even when all schedule assertions pass.
