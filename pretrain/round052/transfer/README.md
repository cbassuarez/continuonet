# Timing an existing upward spread on fresh bass lines

## Locked material

The [plan](PLAN.md) and [panel](panel.json) locked 24 original bass interval patterns outside 208 earlier shapes, including the R030 and R051 development requests. Sixteen are single statements. Eight repeat a ground with a maintained seventh into a major or minor dominant, then finish on the tonic. The parser verified lengths and harmonies before either player ran. For each design we fixed four distinct harpsichord seeds and one organ control at the first seed. Each archive played the same 120 ordinary jobs without retries. One further explicit request per design used its first harpsichord seed, cycling through rise, even and off.

The [measurement rule](METHOD.md) was fixed before R052 replay. The timings come from MIDI-verified finger contacts and the integrated clock. The same R048 independent analysis checks literal motions, bindings, seventh rank, third and sustained overlap, together with the native hand and closure checks. The driver verifies the actual archive files as well as the ZIP. The proposed automatic operation must preserve every key and release, all assignments, the clock, registration, bass, other voices, earlier and later contacts and the measured activity flag. Only the middle or highest attack of one existing rising grip may move. These calls pass no added style, study, or continuation instructions.

## Which early attacks were actually free?

In 1,132 harpsichord bass positions the R051 player produced 66 recognizable rising groups across 47 readings. The observation uses three high keys struck within 240 ms of the bass, no more than an octave apart, continuing together at least 32 ms. The two upward gaps must be at least 8 ms and span at least 48 ms. A sounding group may still belong to a committed line, a cadence or a tie.

* Twenty-four passed the initial free screen for a base action without a prior bind, omission or protected event.
* Six passed the complete R049 grouping, protection and 450 ms duration tests. The first failing grouping checks recorded 26 committed lines, 15 cadences, 13 outgoing ties, three marked approaches, two failures of grip or carry count and one omission.
* The six eligible rises came from five readings on four bass designs. Only the first in each reading could be retimed. The other 15 eligible compact and two irregular grips were outside this test. None of the 11 organ rises passed the complete grouping screen. No reading had an already accepted R051 memory intervention.

These counts describe the ordinary source, before any replacement or survival test.

## What changed

[Five of 96 ordinary harpsichord requests changed](results.json). All five first offers played. The 91 other harpsichord jobs and all 24 organ controls kept the same MIDI, performance record and assignments. Every job passed the key and assignment checks. Both builds preserved all 80 marked seventh joins, the same 72 with both grips sounding for at least 80 ms per side. All 111 directed motions and 336 prior binds survived. No unrelated attack, fingering, release, bass, clock, measured activity flag or registration changed.

The pairs of numbers are the played intervals from low to middle and middle to high key, in milliseconds. The index and event are zero-based in the [case ledger](cases.csv). Positive shifts delay the key.

| Index, event | Key | Seed | R051 | R052 | Shift of middle, top |
| --- | --- | ---: | ---: | ---: | ---: |
| 46, 0 | F | 523665 | 56.44, 58.79 | 92.50, 65.84 | +36.06, +43.11 |
| 48, 0 | F | 523691 | 45.22, 27.59 | 59.78, 102.70 | +14.56, +89.67 |
| 55, 0 | A minor | 523794 | 77.60, 37.57 | 52.28, 26.14 | −25.32, −36.76 |
| 66, 3 | D minor | 523949 | 39.84, 25.68 | 44.27, 90.31 | +4.43, +69.06 |
| 100, 2 | C minor | 524433 | 58.82, 56.50 | 60.37, 102.16 | +1.55, +47.21 |

Reading 48 left a second eligible rise at event 9 untouched. Reading 100 changes a gesture before the minor half cadence and retains both A♭–G joins. Each draw matches the frozen R049 distribution at the selected seed and position. Maximum absolute gap error was 0.59 ms.

## Distribution check

The two-gap energy score compares the timing distribution actually delivered on all five selected events to held ACoRD rises. Lower scores indicate closer distributions. Each selected event receives equal weight. Within each work the reference gives each performer equal weight and shares it across takes and events, following [the R048 scorer](../../round048/roll/learn.py). The held works were excluded from the R048 training fit and reused in earlier evaluations. The new material here is the input panel.

| Reference | Rises, players | R051, ms | R052, ms | Change, ms |
| --- | ---: | ---: | ---: | ---: |
| Work 004 | 92, 6 | 31.64 | 25.43 | −6.21 |
| Work 005 | 112, 5 | 32.85 | 24.06 | −8.79 |

The sign held when each of the four bass designs was omitted separately. The smallest improvements were 2.03 ms and 5.74 ms respectively. Two readings share a design. Five events are insufficient to establish general transfer, fit a placement rule, or assess the distribution of the 12 possible draws. No listening, streaming or browser inference is claimed.

## Explicit precedence

The 24 locked explicit requests kept their original MIDI and fingers. Eight rise and seven even controls declined, one even played, and all eight off controls stayed off. A [post-hoc test](precedence.json) then targeted each of the five changed sites with each mode in both builds. All 15 matched R051 exactly. An explicit rise produced the new ordinary MIDI in every case. Even played in 48 and 66, preserving the earlier plain MIDI in the other three. Off recovered R051 ordinary MIDI five times. These repeated controls share the original inputs.

## Reproduce

Run serially from the repository root with both sealed players, their ZIP files and the R048 licensed local evidence available.

```sh
t=pretrain/round052/transfer
candidate=round052/player-1b2a8b9c5ff3
pin=d55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf
.venv/bin/python -IB "$t/design52.py"
.venv/bin/python -IB "$t/read52.py"
.venv/bin/python -IB "$t/count52.py"
.venv/bin/python -IB "$t/read52.py" "$candidate" "$pin"
.venv/bin/python -IB "$t/test52.py" "$candidate" "$pin"
.venv/bin/python -IB "$t/precedence.py"
.venv/bin/python -IB "$t/precedence.py" "$candidate" "$pin"
```

The complete native records stay under local/round052/transfer. The two count reports give each eligibility denominator. The paired report includes measured times, draw cells, shifts, energy sensitivity and exceptions.
