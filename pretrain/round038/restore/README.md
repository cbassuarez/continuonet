# What the automatic answer recovers

**38 of 96 requests gained one legal turn across 11 of the 12 original shapes.** All 58 declines kept the complete ordinary R036 MIDI and finger hashes. Every change used the first feasible arrival marked by the reservation, with no other contact, transfer, finger or clock change. All 202 other arrivals stayed untouched. [Sealed R038 counts](player-16c2763d2d43.json) include both keyboards and third qualities.

| Stage | Arrivals | Requests |
|---|---:|---:|
| Frozen panel | 240 | 96 |
| Fault recorded in the initial solve | 113 | 75 |
| Fault with earlier right-hand activity | 75 | 53 |
| Marked by the reservation | 70 | 49 |
| Marked and earlier activity actually gone | 69 | 48 |
| Marked with a legal adjacent-finger route | 44 | 38 |
| Answered, at most one per request | 38 | 38 |

The `displaced` flag slightly overcounts lost activity. In request 90, slot 15, all seven `close07` attacks survived unchanged. The existing commitment prevented a second ornament there. Across the 70 marked positions, 18 were already committed and eight others lacked an adjacent-finger solution. Requests 10, 64 and 65 skipped an earlier ineligible mark. Six requests had two legal marks and used only the first. There were 87 legal positions overall if choosing an explicit slot, including those outside this policy.

**The player supplies a new gesture.** Only requests 16, 17 and 64 matched the earlier pitch sequence. No answer reproduced both pitches and tick intervals. For example, on the first C-minor return of request 3, the two earlier strand attacks on B♭4 and D5 gave way to plain support after repair. The answer moved B♭4 down to A♭4 and back. The G remained held. This comparison counts tagged right-hand activity only, excluding ordinary placement, spread and resolution.

Of the 38 changes, 33 came on returns and five before a written ending. There were 20 on harpsichord and 18 on organ, 16 on V and 22 on v. The fifth moved in 28 and the third in ten. These are mechanical opportunity counts on paired exercises. The 13 ordinary readings with 16 outstanding cadence faults all remained unchanged. No new errors arose in this replay.

## Native replay

[Verification script](replay.py) · [Counts](counts.py) · [Frozen external panel](../transfer/PLAN.md)

Each of the 96 original requests runs once with `answer='restore'`. The paired source is the earlier R036 performance and its independently tried R037 routes on the same score and seed. A read-only observer in each worker copies the initial key actions as they enter the ground repair. Another observes the ordinary result entering the answer selection. Both call the original functions once with their original arguments. The public call, model, score and seed are unchanged throughout. There are no retries or alternate seeds.

The test distinguishes three stages.

1. The **initial solve** can have activity on a faulty arrival. Count right-hand action kinds other than placement, spread and resolution. Check the repair record against the actual actions at each arrival whose faulty approach received a reservation.
2. The **ordinary reading** must equal the frozen R036 MIDI and complete finger assignments. Compare retained activity on each marked arrival. Keep any remaining harmony errors in the denominator.
3. **Restore** may edit the first marked arrival with a legal adjacent-finger route in the frozen probe. Check the order of attempted slots, chosen direction and role, emitted MIDI and complete assignments against the frozen route and byte ranking. Compare all other keys, fingers and transfers to the ordinary reading. Recheck the keyboard, clock, temperament, registration, voice attribution, settled pitches, lower part, held root and passage-wide cadence tests. Declines require the ordinary MIDI and finger hashes.

Comparing pitches and tick intervals uses all non-placement right-hand attacks in the earlier gesture against the three on the answered note. A match would establish the same sounding keys and timing for those attacks only. This native comparison does not assess audibility, stylistic preference or historical practice.

## Reproduction

Use the verified local R036 and R038 archives and the frozen [transfer study](../transfer/study.py) and [ranking results](../transfer/validate.py). If the two local transfer JSON files are absent, rebuild them first by running `study.py` and `validate.py` from the transfer directory. From the repository root run

~~~sh
.venv/bin/python -IB pretrain/round038/restore/replay.py
.venv/bin/python -IB pretrain/round038/restore/counts.py
~~~

The compact report records hashes of the candidate, observation and prediction inputs, scripts and complete replay. Detailed per-slot data stay in `local/round038/restore/`. Both scripts accept an alternative extracted R038 archive path as their sole optional argument.
