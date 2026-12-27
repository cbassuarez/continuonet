# What a requested right-hand stroke changes

**R048 preserved the ordinary performance outside the requested stroke in all 88 comparisons.** Four active strokes played. All 84 idle requests matched the ordinary MIDI, assignments and performance ledger. The two builds produced identical ordinary records in all 40 cases. No calls failed to return a reading.

| Paired check | R047 | R048 |
|---|---:|---:|
| Active request preserving the schedule outside the stroke | 43/64 | 64/64 |
| Same check with additional metadata checks | 35/64 | 64/64 |
| Executed strokes preserving the surrounding schedule | 2/5 | 4/4 |
| Active declines with identical MIDI and fingers | 41/59 | 60/60 |
| Off with identical MIDI and fingers | 2/12 | 12/12 |
| Protected requests declined with identical MIDI and fingers | 2/12 | 12/12 |
| Active requests passing the whole-reading judge | 45/64 | 64/64 |
| Complete retained-seventh joins under active requests | 19/48 | 48/48 |
| Continuous held root | 30/48 | 48/48 |
| Both grips supported for ≥80 ms | 17/48 | 39/48 |

R047 active requests altered unrelated contacts in 20 cases. Four changed a bass assignment and three changed the clock. In 12 cases the whole-reading judge found a wrong register or third at the seventh, and in seven the seventh was reattacked. R048 kept every bass contact and assignment, earlier and later keys, incoming holds, transfers, original principal releases, tempo and registration. All 71 ordinary marked motions, including 25 outgoing motions, and 233 binds persisted. Nine ordinary joins still fall short of the 80 ms measure. Both minor cases with an actual R048 stroke retain full support on both statements.

| Index and instrument | R048 gesture | Evidence in the performed slot |
|---|---|---|
| 8, A minor V harpsichord | passing at 13 | Scale step lifted 9.01 ms before the target |
| 18, C minor v harpsichord | crush at 10 | Semitone overlapped its target by 41.68 ms |
| 33, D major organ | alternate at 5 | Nine strokes in three sweeps, with 94.59 and 87.38 ms full lifts |
| 37, F major organ | held_down at 9 | Upper G kept between the two C attacks, spread over 173.7 ms |

R048 retained the exact organ MIDI and assignments for the alternate and descending gestures. Case 8 now keeps the approaching seventh intact. Case 18 originally declined. R048 declined the matching organ passing request at 9 because of an outgoing tie. It also declined redistribution at 33, where R047 had changed the bass finger from 2 to 5. No held_up or redistribute request played on R048. Four applications among 64 requests provide limited evidence about availability. This test does not establish a preferred rate.

## Design

The [plan](PLAN.md), [panel](panel.json) and [lock](frozen.json) precede both runs. The ten original written patterns have distinct interval sequences modulo 12, checked against 134 earlier shapes. Each repeats twice and ends with a separate tonic. Six minor patterns pair V and v over the same keyboard, clock and seed. Four tonic major patterns use two seeds. All ten use both harpsichord and organ. There are 40 ordinary performances per archive.

The reader gets 64 fresh calls requesting the first available active stroke in score order, 12 off calls and 12 negative controls at explicit protected events. Each ordinary minor performance supplies one active request and one control. Indexed controls target six 763 approaches and six 853 arrivals. They use one keyboard per position, so position and keyboard are confounded. Controls reuse ordinary performances and the 88 requests are dependent.

## Checks

Every trial uses reader.chains with only stroke added to the frozen config. The driver verifies the MIDI against every action and finger assignment, checks substitutions and resets, MR09, native stroke evidence and the ordinary whole-reading judge. The comparison then recovers the performed gesture from decoded pitches, hands, timing and overlap. The R043 checker measures literal directed ranks, coverage, continuous root, sounded third and whole-chord support on both sides. The R046 checker tracks explicit marks and binds. An 80 ms pair requires each complete upper grip, its bass and the same crossing root together for at least 80 ms.

In the case ledgers, scheduled requires the ordinary reference, no changes to other notes or fingers including carries, bass or transfers, no move into protected events, preserved tempo, registration, principal releases, score, marks and obligations, and a complete physically checked reading. An idle call must retain identical MIDI. Isolated also checks full hashes of all other voice lines and the performance record on idle calls. A metadata-only discrepancy on this stricter check is separate from altered notes. Refusal counts in results.json distinguish calls from individual rejected slots probed by the player.

## Reproduction

Use one process serially from the repository root with both sealed players unpacked beside their ZIPs.

```sh
t=pretrain/round048/transfer
a=round048/player-0a2d2d20a6ae
pin=051ab49748de66a527aaf1162e97aa9a14fb66d9aa38f7c69987c2abb67bf35c
.venv/bin/python -IB "$t/design48.py"
.venv/bin/python -IB "$t/read48.py" round047/player-03ffe500868c
.venv/bin/python -IB "$t/read48.py" "$a" "$pin"
.venv/bin/python -IB "$t/test48.py" "$a" "$pin"
```

[Results](results.json), [R047 cases](player-03ffe500868c.csv) and [R048 cases](player-0a2d2d20a6ae.csv) use zero-based indices. Native records remain under local/round048/transfer. This panel tests explicit requests and ordinary whole readings. Streaming, automatic placement preferences, audible distinction in a browser and listener judgments are outside it.
