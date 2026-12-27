# Independent hand and turn checks

**Three exposed examples passed on seal `6dd3c984d187`.** The R045 ordinary and empty-continuation calls agreed on every note, clock and assignment. Compared with R044 each reading split just one right-hand key into three. The other 223 assignments across the three performances stayed exact, including both finger transfers and every lower contact. All seven retained sevenths passed. Only the longer example has a marked outgoing duty.

[Plan](PLAN.md) · [Requests and archive pin](fixtures.json) · [Measurements](6dd3c984d187.json) · [Independent checks](audit.py) · [Harness](check.py)

| Earlier panel and index | Slot | Observed fragment | Finger on plain key → three fingers | Shift in ticks | Auxiliary ms | Settled / returned ms |
|---|---:|---|---|---:|---:|---:|
| R028 5 | 3 | C5–B♭4–C5, entire three presses | 3 → 4–3–4 | 0 | 103.697 | 664.926 / 197.895 |
| R028 7 | 3 | C5–B♭4–C5, last three of five | 4 → 4–3–5 | −80 | 101.224 | 919.115 / 100.414 |
| R044 25 | 7 | E4–F4–E4, last three of four | 1 → 1–2–1 | 0 | 70.394 | 189.788 / 356.111 |

The first two restore the third of the local minor arrival. The last restores the fifth and still releases E4 into D4 at tick 23040 on rank 1 in the marked tenorizans. Slots and ranks are zero based. All examples use harpsichord in D minor and the original octave. They provide no direct test of octave displacement, other keys or organ.

## What was checked

The R044 run observes and hashes the unplayed draft at entry to ground planning and at whole-score reservation. The recovered figure must match the same rank's contiguous source strikes in pitch, attack and release, with each note actually present in draft MIDI. Outer boundaries come from the R044 principal. The outgoing gap, auxiliary width and incoming gap all keep their source tick counts. The checker independently computes the minimum permissible shift and integrates the recorded tempo. All three auxiliary durations also match in physical time.

The same crossing key, literal bass and other moving key must support the return. Each target grip must be present through the one-fifth probe, settle together for at least 150 ms and leave 100 ms on the final principal. The test compares the directions, all other actions and fingers, tuning for the sounded keys, emitted evidence and ledger rank. It also invokes native keyboard, fingering and cadence checks. The transport retains the entire hand with zero edits and pause.

Each example passed eight reader evidence corruption tests and six independent corruptions of source strikes, shift, unrelated finger, clock, role and width. Interrupting at the local revision restored hooks and context. Forcing the final check to decline every attempt recovered the complete R044 reading, followed by a clean ordinary rerun. The explicit cadence study, one-event cut and following request matched R044. Both readers declined the following request for R028 5. The other two matched the continuation state including retained fingers.

## Reproduce

Run `.venv/bin/python -IB pretrain/round045/guard/check.py` from the repository root with the two pinned extracted archives and ZIP files. The process replaces its interpreter between versions. R044 draft observations stay under `local/round045/guard/`. This is a serial regression on three supplied developmental examples. It measures neither new-panel performance nor listener preference.
