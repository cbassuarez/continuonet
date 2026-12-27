# Can a repaired hand keep its original gesture?

**Five of 128 readings played a recovered gesture under the sealed player's nearest-tick timing. Three meet the literal millisecond thresholds.** The five changes span three of sixteen new written lines and add fourteen right-hand attacks. The strict subset spans two lines and adds eight. The two timing misses mean this archive fails the [literal timing requirement](../LOCK.md), despite showing that transfer is possible. This report records the locked archive without changing settings or rerunning any alternative clock.

[Paired results](results.json) · [R040 capture](candidate.py) · [Independent checks](check40.py) · [Aggregation](summary.py)

## What changed

| Index | Key and meter | Instrument | Arrival | Role | Fingers | Added strikes | Inner shift, ms | Joint settling, ms | Final strike, ms |
|---:|---|---|---|---|---|---:|---:|---:|---:|
| 7 | C minor 4/4 | Organ | v at 15 | Third | 4–5–4 | 2 | +16.654 | **149.886** | 531.949 |
| 17 | A minor 4/4 | Harpsichord | v at 23 | Third | 4–5–4 | 2 | 0 | 1191.887 | 720.083 |
| 18 | A minor 4/4 | Harpsichord | V at 23 | Fifth | 3–4–5–4–3 | 4 | −495.374 | 1052.057 | **99.729** |
| 21 | A minor 4/4 | Organ | v at 23 | Third | 4–5–4 | 2 | 0 | 1209.324 | 720.193 |
| 85 | A minor 6/8 | Organ | v at 7 | Third | 5–4–5–4–5 | 4 | 0 | 613.354 | 1780.968 |

Indices and positions count from zero. The two bold durations fall below the written 150 ms and 100 ms minima by less than half a tick. Index 7 settled for exactly 149.886290625 ms. Index 18 returned for approximately 99.728772917 ms. The JSON stores exact integer numerators and denominators for every case. The player's nearest-tick implementation accepted both. A literal comparison leaves indices 17, 21 and 85, all with minor arrivals. No claim about a preference for v follows from this small subset.

Each earlier line was a closed path on the same third or fifth. The pitches and octaves stayed exact in all five changes. In 18 the fifth moved from the middle voice to the top voice. Its five strikes climbed two steps and returned. In 85 the upper part instead visited its lower neighbor twice. Three changes kept all inner dates, two shifted those dates as a unit. Each kept the internal durations and gaps. Every first attack and final release followed the corrected principal's boundaries. This changed the interval between the first and second attacks in all five cases. None reproduced both outside boundaries of the initial proposal.

All five kept the original principal finger. The other moving voice, held root, earlier attacks and their complete releases and assignments, full lower hand, registration and clock stayed fixed. The next phrases kept all pitches and their order. Fourteen later right-hand contacts changed attack or release timing, by at most 19.242 ms. No later finger or transfer changed.

## Coverage

| Position | Written | Reserved | Earlier activity gone | Tried | Played |
|---|---:|---:|---:|---:|---:|
| Return | 192 | 98 | 82 | 9 | 1 |
| Before separate tonic | 64 | 46 | 23 | 7 | 4 |
| Terminal | 64 | 38 | 0 | 0 | 0 |
| All | 320 | 182 | 105 | 16 | 5 |

The initial performance had nonbasic right-hand attacks at 106 reserved arrivals. One remained active after the ordinary repair, so 105 represent lost activity. Ninety of these were individually faulty. Three successes addressed individually faulty positions. Indices 17 and 21 restored activity at later positions reserved as part of a longer correction. The hand tried seventeen routes across sixteen requests. Eleven requests exhausted their offers unchanged. Index 21 succeeded on the second offer after the earlier finger check rejected the first.

All 128 paired calls returned native readings. The 123 unchanged calls retained identical MIDI, assignments, structure, action schedule, registration, clock and approach evidence. Both versions passed the complete independent test on 111 readings and 295 individual arrivals. The same 17 readings still had 25 faulty arrivals. No previous pass or simultaneous early grip was lost. No terminal arrival changed.

## Protocol and reproduction

[Plan](PLAN.md) · [Written requests](panel.json) · [Score manifest](frozen.json)

The panel has sixteen distinct bass lines and 128 requests. Each line appears in both third qualities at identical seeds on each keyboard. The manifest keys match the `design` field of the requests. Its `arrivals` are zero-based, including the final return or control. The `offset` and `duration` are written quarters. A depth of three means the chord content explicitly includes the local root on all three harmonies immediately before the seventh. A depth of zero excludes it from the immediately preceding chord.

From the repository root, with the sealed R039 archive and its extracted directory available, run

~~~sh
D=pretrain/round040/transfer
.venv/bin/python -IB "$D/freeze.py"
.venv/bin/python -IB "$D/capture.py"
.venv/bin/python -IB "$D/baseline.py" 209565cc4c3c3e0e1d0e5ca04b4835c61c52f458019d3afabbec56505b1a6da7
~~~

[Score verification](freeze.py) checks literal figures and bass intervals before inference. [Capture](capture.py) verifies the archive, uses the original ordinary call and the written seed once, then checks the physical keyboard, assignments, MIDI and complete reading. Two workers use a single numerical thread each. A read-only observer copies the initial structure, actions and registration at the entrance to the ground planner and calls through with the same arguments. [Baseline verification](baseline.py) checks the stored records against the score and the independent chord audit. Existing evidence must reproduce byte for byte.

The file `local/round040/transfer/player-4229d35dfbfe.json` holds the complete private baseline in input order. Each delivered entry contains its `initial` proposal and its ordinary delivery. The latter includes exact MIDI notes in ticks, tempo, assignments, action list, voicings, registration and ground audit. Entries under `audit.joins` distinguish a reservation, a recorded issue, earlier and later activity, and the independent tests. The `before` and `after` lists contain start tick, end tick, pitch and action label for right-hand attacks at that arrival other than placement, spread and resolution. A marked arrival had earlier activity, a reported fault and a reservation. A lost one also has no such activity afterward. The complete initial actions remain available to scrutinize any different definition. The original solve can be faulty.

The independent verdict requires the bass notes, exact three-rank motion and register, the same upper key sounding across the join, at least one fifth coverage of each moving line on each side, and the requested third without its opposite at the one-fifth probe. Simultaneous full grips at that probe and the exact phase of the upper attack are separate observations. A declined ordinary call remains in the matrix with its reason.


After the [method lock](../LOCK.md), run the sealed R040 comparison from the same repository root.

~~~sh
D=pretrain/round040/transfer
.venv/bin/python -IB "$D/candidate.py"
.venv/bin/python -IB "$D/check40.py"
.venv/bin/python -IB "$D/summary.py"
~~~

The candidate capture records the original solver's strikes, sorted offers, attempted routes and final voice hearing through observers that call the archived routines as supplied. The paired checker verifies each proposed pitch against the R039 draft's actual strikes, derives the expected scale and neighboring fingers, computes the feasible timing interval using the decoded tempo, and compares the admitted contacts and all protected commitments against the ordinary R039 performance. The aggregate counts literal time minima separately by exact integer arithmetic. The test establishes mechanical transfer only. It provides no human preference or historical-frequency evidence.
