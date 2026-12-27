# R041 regression on the 128 R040 requests

[Plan](PLAN.md) · [Original panel](../../round040/transfer/panel.json) · [Results](results.json)

The correction clears both exact timing minima on all five recovered gestures. It also writes the moving voice and the complete pitch pattern to the ornament history. This is a replay of exercises used to diagnose the faults. It supplies engineering evidence only.

| Index | Voice that moved | Earlier estimate | Recorded shape and voice | Joint support, ms | Final note, ms |
|---|---|---|---|---:|---:|
| 7 | Top | Upper neighbor, top | Upper neighbor, top | 150.866 | 530.970 |
| 17 | Top | No sign, top | Upper neighbor, top | 1191.887 | 720.083 |
| 18 | Top | No sign, top | Three-pitch line, top | 1051.239 | 100.546 |
| 21 | Top | No sign, top | Upper neighbor, top | 1209.324 | 720.193 |
| 85 | Top | Alternation, middle | Alternation, top | 613.354 | 1780.968 |

The earlier estimate is the original detector on the R041 contacts. For 17, 18 and 21 the detector recorded activity without a sign. Index 85 had the correct family but associated the alternating figure with the middle voice. The literal strike ledger shows the top voice moved in all five. The independently observed memory calls stored families 2, 2, 3, 2 and 1 respectively against the descriptor for rank 2, counting from zero.

## What changed in the music

* Against R039, the same five readings regained fourteen right-hand attacks. The other 123 readings kept their earlier MIDI and assignments. Fourteen later contacts in the five changed readings moved by at most 19.242 ms. No subsequent finger or transfer changed.
* Against R040, 126 of 128 complete MIDI and assignment hashes matched. The internal dates of the figures moved one tick later in index 7 and one tick earlier in 18. No subsequent contact changed. The same 111 of 128 readings and 295 of 320 written arrivals passed the full cadence tests.
* Against R040 with its minimum clock durations rounded upward, all 128 readings matched in MIDI, complete assignments, action schedule, offers and selected routes. The four corrected memory observations have no demonstrated audible consequence on these requests.

## What the comparison checks

[run41.py](run41.py) uses the sealed R041 reader at the original seed and intercepts the archive write after it returns. It records the accepted sign category, the matching descriptor's position and the actual committed strikes. The observers preserve solver inputs and call through without changing the responses.

[check41.py](check41.py) compares the result to the hash-verified R039 and R040 captures. It uses the prior physical comparison and recalculates integer tick minima with upward rounding, then checks exact time numerators with no tolerance. It tests source role, rank, literal notes, directed steps, outer limits, support, spelling, unchanged preceding keys, left hand, commitments, clock, registration, complete joins and subsequent releases and fingers. The separate timing-only comparison reads [the one-sided control](../../round040/clock/PLAN.md) produced before the hearing correction.

From the repository root with the original archives and cached comparisons available, run

~~~sh
D=pretrain/round041/transfer
P=local/round041/player-724c04d7e33e
.venv/bin/python -IB "$D/run41.py" "$P"
.venv/bin/python -IB "$D/check41.py" "$P"
~~~

Each full capture uses two single-thread workers. It requires identical bytes if a prior R041 capture exists. The checker reads the two R040 transfer snapshots and 128 timing control files in the local R040 directory. The detailed R041 schedules and comparisons stay in `local/round041/transfer/`.
