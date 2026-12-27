# R056 alternating keyboard sweeps

**No three-sweep gesture sounded.** All 24 ordinary fixed-clock readings reproduced [the existing R056 baseline](../../transfer/baseline.json). All 24 directed calls with `stroke={'mode':'alternate'}` and no event specified declined. No pair qualifies for a sampler comparison. Neither arm contained the nine-strike pattern with two full lifts. The [locked plan](PLAN.md) fixes six previously tested four-bar exercises on two instruments in 3/4 and 6/8. Each whole call uses two statements, a separate tonic and 80 quarter notes per minute.

[Results by request](results.json) preserve the first veto at each of 368 inspected slots. The reader excluded 112 reserved for cadence, finish or memory, then 221 committed lines and 35 incompatible grips or carry counts. These are ordered checks. None reached fingering of a new pattern. This measures the eligibility of these six exercises and supplies no general estimate for other textures.

## Six declines still change the ending

All 24 declined results equal their internal stroke reference. Only 18 also preserve the ordinary reading exactly. At indices 0, 2, 4, 6, 8 and 10, all harpsichord, ordinary playing had an automatic final spread. The explicit path skips that choice in [perform54.compose](../../../../local/round056/player-67eddc763680/r054/perform54.py) and starts with its earlier reference. The affected upper attacks arrive 95–441 ticks earlier. On 8 and 10 two closing fingers also change. The reference digest matches the pre-spread digest in each case.

All 48 readings passed key, continuous fingering, transfer, ledger, held seventh, schedule and prior destination checks. Both arms deliver the same 40 marked motions, 153 prior destinations and 16 literal seventh crossings. Every contact and finger preceding the last tonic, the whole lower hand, registration, clock, final pitches and releases are unchanged. Preserving the actual ordinary result on a declined public call remains an integration issue.

## Repeat

From the repository root, use the original sealed R056 player. The first command regenerates ignored private snapshots. The second reads only those locally generated snapshots and verifies existing results.

~~~sh
d=pretrain/round057/brush/native
.venv/bin/python -IB "$d/capture.py"
.venv/bin/python -IB "$d/verify.py"
~~~
