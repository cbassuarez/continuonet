# R036 streaming regression

The two ordinary F-minor readings changed exactly as intended. The R034 player reproduced the R035 base MIDI, and R036 reproduced the R035 earlier preparation MIDI at the same clock. For both instruments, each streaming request still started from the R035 base. The join planner could then retry or refuse as usual.

| Request | Harpsichord, major arrival | Organ, minor arrival |
|---|---|---|
| Keep 4 | reserve, 29 contacts | reserve, 27 |
| After the first cut, keep 4 | reserve, 29 | reserve, 27 |
| After both cuts, play through | reserve, 81 | reserve, 81 |
| Empty continuation object | reserve, 81 | — |
| Keep 2 | ordinary, 20, owes F4 | — |
| After the two-event cut, start on C major | refused by all three attempts | — |

For each comparison the eight accepted jobs contributed 375 emitted contacts, including replays across different requests. Both players made one fingering edit on each four-event cut and added no pauses. They matched on all attack and release ticks, pitches, hands, finger assignments including any transfers, clocks, source MIDI, retry details and serialized continuation digests. The incompatible entrance produced identical refusal details. Each process ran the sequence, a whole reading, the same sequence again and another whole reading. All repeats matched and the R036 streaming flag cleared after each call, including refusal. There were 44 native calls across the two players.

Run `.venv/bin/python -IB pretrain/round036/continuity/check.py` from the repository root with the local R034 and R036 archives, extracted players and R035 take manifest available. The check pins inputs, runs each player in its own process, validates the source and committed physical schedule, round-trips continuation tokens through JSON, and writes the shared results to [results.json](results.json). The middle harpsichord request also passes an identity projection in seconds. These cases cover one seed, one practice and two related settings. They do not test simultaneous calls, a browser, or perceived quality.
