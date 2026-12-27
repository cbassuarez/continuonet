# How much of the next statement needs to be reserved?

On the seventeen exposed R039 changes, freeing all later approaches **increased the risk of a broken cadence**. The hand that reaches the following statement can differ from the one that originally played it. A formerly correct join sometimes needs fresh preparation.

| Reservation during generation | Correct readings | Different MIDI among successes | Additional right attacks among successes | Additional nonbasic right attacks |
|---|---:|---:|---:|---:|
| All from the first fault onward, R039 | 17 | — | — | — |
| Only the first faulty approach | 13 | 10 | 26 | 31 |
| Each originally faulty approach | 16 | 8 | 22 | 26 |

The extra attacks all occur after the first repaired arrival. Four previously correct arrivals had lost activity. The last policy brought back 3 of 9 attacks in R038 request 57, 9 of 9 in request 61, 4 of 4 in request 83, and 2 of 2 in the fresh G minor request 87. Counts alone cannot establish the same notes, rank or timing. R039 transfer request 61 in A minor still failed the whole-phrase test. The present reader keeps the full reservation.

The [experiment](measure.py) changes only the subset sent to the native schedule in an isolated process. It leaves the set of written obligations intact. A rejection contributes no gain to the table. No candidate is sent to the playing queue. The decision trace of this diagnostic still reports the full set of obligations. The actual requested subset, activity by position and refusals are separate in [results](results.json). Reusing the same planning attempts makes this an exposed comparison. It cannot support a new default without independent trials.

Run `.venv/bin/python -IB pretrain/round039/selection/measure.py` after the replay and transfer comparison.
