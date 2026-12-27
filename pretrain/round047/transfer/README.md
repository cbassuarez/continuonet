# Does a requested lower pincé change anything else?

R047 kept the rest of the performance intact on all 40 harpsichord requests. R046 did so on eight. **Both played just three turns.** The advance here is preserving the surrounding music even when declining an ornament.

The lock in [PLAN.md](PLAN.md) and [frozen.json](frozen.json) precedes both runs. Ten new interval patterns were disjoint from 120 earlier shapes under pitch-class transposition. All repeat twice and finish on the tonic. The eight minor patterns give 16 V and 16 v cases at matched seeds. Two major patterns add eight tonic cases. Each site was selected from notation, two bass attacks before the local fifth or tonic. None was selected by availability. Case and event numbers start at zero.

| Main requests | Ordinary | R046 pincé requested | R047 pincé requested |
|---|---:|---:|---:|
| Whole readings passing join29.judge | 40 | 9 | 40 |
| Complete 763 → 853 joins | 64 | 14 | 64 |
| Crossing root held | 64 | 32 | 64 |
| Complete with both grips sounding ≥80 ms each | 53 | 9 | 53 |
| Right-hand attacks | 2,861 | 3,108 | 2,861 |
| Original outgoing marked motions retained | 22 | 17 | 22 |
| Original binds retained | 212 | 172 | 212 |
| Declines changing MIDI | — | 29/37 | 0/37 |
| Turns with no unrelated changes and passing all checks | — | 0/3 | 3/3 |

All ordinary records matched between archives, including the two organ controls. All 188 calls yielded native verified schedules with legal finger assignments. The separate whole-reading judge caught 19 wrong-register or third errors and 12 reattacked sevenths on R046 main requests. It accepted all R047 readings. Both versions preserved registration, tempo and every other lower contact. R046 changed right-hand assignments on all 32 minor requests, dropping 868 contacts and adding 1,115. It lost 45 previously supported joins and gained one, leaving nine. R047 kept all 46 marked motions and every ordinary right-hand contact. Eleven ordinary joins still lack 80 ms on both sides.

R047 case **19** in C minor played E♭3–D3–E♭3 with fingers 2–3–2 in the second statement before v. Cases **24 and 25** in A minor played E3–D3–E3 with 1–2–1 in the first statement before V and v. These three performances retain all six complete joins with 80 ms support. Each turned one lower contact into three while keeping its start and end. The returns sounded for 412–640 ms, at least 70% of the original duration. Nearby upper notes were at least 16 semitones higher. R046 instead played 18, 24 and 25. On the ordinary R047 hand, 18 declined for crowding or competing attack.

R047 declined 21 main requests for crowding or competing attack, four for limited return time, four for chromatic collision, four for an unclear auxiliary and four for cadence protection. All eight tonic requests declined for crowding or competing attack. All ten separately targeted cadence controls and both organ controls declined on both archives. Nine of those controls changed unrelated music on R046, none on R047. The cadence controls reuse ordinary readings and do not enlarge the main denominator.

## Reproduction

From the project root with both sealed players and their ZIPs available, use one process per build.

```sh
t=pretrain/round047/transfer
.venv/bin/python -IB "$t/design47.py"
.venv/bin/python -IB "$t/read47.py" round046/player-6c38808a3485
.venv/bin/python -IB "$t/read47.py" round047/player-03ffe500868c
.venv/bin/python -IB "$t/test47.py"
```

The driver checks archive and unpacked manifests, calls ordinary reader.chains and repeats with only pince={'event':e} added. It matches decoded MIDI to every action and assigned key, checks key resets, substitutions, MR09, retained contacts and join obligations. The independent comparison restores the one shortened principal to the played return's release and removes just the two additional strikes. All other assignments, transfers, times and metadata fingerprints must match. Declines also owe identical MIDI bytes. The clearance probe uses 1 ms tick-rounding allowances. The 80 ms test requires the actual bass and three exact upper notes sounding together on each side with the same held root. The threshold is a separate diagnostic.

[Results](results.json) and the [R046](player-6c38808a3485.csv) and [R047](player-03ffe500868c.csv) case ledgers include refusals. Native records and comparisons stay under local/round047/transfer. This tests a bounded explicit request on whole performances. Three turns on two written patterns provide limited evidence of placement. Automatic selection, listener clarity and browser playback remain untested here.
