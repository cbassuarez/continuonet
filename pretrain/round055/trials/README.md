# R055 on the locked 318 calls

**All 128 written 763–853 joins now use the exact held key and correct moving ranks.** Eighty-seven sustained both full harmonies with that key for at least 80 ms, up from 76. No side fell below its prior duration capped at 80 ms. The remaining 41 joins lack that stronger support on at least one side. Each treatment of a given line is a separate observation. This is a regression test on previously seen exercises.

[Plan](PLAN.md) · [Paired results](player-f064816d40a2.json) · [All 318 calls](player-f064816d40a2-cases.csv) · [Every written crossing](player-f064816d40a2-sevenths.csv) · [Stream cuts](player-f064816d40a2-stream.json)

| Result | R054 | R055 |
| --- | ---: | ---: |
| Requests producing a verified schedule | 318 | 318 |
| MIDI different from own plain control | 156 | 151 |
| Declined gesture, plain schedule preserved | 95 | 100 |
| Complete rolling passages | 97 | 92 |
| Closing treatments | 61 | 61 |
| Recognized written retained sevenths | 108 | 128 |
| Literal rank, direction, third, tie and coverage checks passed | 108 | 128 |
| Both sides with full simultaneous 80 ms support | 76 | 87 |

## Changes and remaining limits

* **293 schedules and fingerings stayed identical.** Twenty changed calls all come from the D minor clause with its final tonic written directly inside the text. The ten organ readings at index 15 now sustain the complete chords with the held A for 161 and 3,955 ms. The ten harpsichord readings at index 14 now hold A but still miss simultaneous support before the join. In the plain treatment D releases at tick 18739. The A that actually crosses enters at 18940, before the bass changes at 19200. The preceding, separately struck A cannot support the later hold.
* The other five changes are declines of two-pass opening waves. Four protect previously bound destinations at indices 4, 5, 12 and 20. Index 21 protects the second organ join in G minor. Its full approach support returns from zero to 539 ms. One of six requested two-pass waves plays. As before, 21 of 24 single-pass waves, six of six lead waves and none of six returning waves play. All six negative requests crossing the preview cut decline.
* Every actual schedule passed the source MIDI, action, key, finger and substitution checks. All 306 literal marked motions in the solved readings survived. The inherited capture script emits a provisional spread warning when a locked resolving key or a tied pitch prevents a wholly ascending attack. The paired check verifies carried, locked and free contacts separately, as in R054. All 29 spreads passed. No mutated arguments, altered declines, losses of previously committed attacks or nonterminal edits on endings alone were found.
* All 67 current binds land. A new passage replaces some unplayed planning. Of 115 plain bind destinations in the 92 affected readings, 39 were no longer struck at their original ticks. All were in or immediately following the requested span. Seventy-four readings changed bass releases, zero changed bass attack ticks or pitches, and 63 changed later upper pitch multisets. Only 13 passages used four attacks per quarter. Seventy-one used six and eight used eight. The short written wave study does not establish a preference for those faster rates.

## Actual crossings

The one programmed crossing is the same internal A repeat at index 8 on ordinary harpsichord, MIDI 81. It sounds 120.19 ms before the new bass, releases before that bass, and returns 62.19 ms after it. The key had 99.33 ms to reset. Finger 5 yields to finger 4. No standalone elision was selected. This panel supplies no direct evidence for the standalone intervention.

The local ledger includes 2,284 retained within-reading boundaries per build, counting every physical contact spanning a boundary and every last-to-first same-key pair beginning no more than 450 ms apart. In R055 these contain 1,291 held contacts and 374 such pairs. The [prior measured-contact predicates](../../round054/seams/PLAN.md) separately find 77 quick re-strike sites and 173 neighbor sites across retained upper parts. Those predicates can overlap and do not prove deliberate elisions. The separate 24 actual job handoffs were unchanged, including eight 48 ms pauses. No key persisted through a cut.

## Reproduce

Run from the repository root. The [adapter](run55.py) redirects only the output directory of the pinned [original capture driver](../../round054/trials/run54.py). It reuses the original 12 lines, order, modes and seeds with no retries. The sealed reader exposes verified54 as an alias. The [paired analysis](audit55.py) independently intersects the bass and exact pitch intervals with the **one crossing contact** on each side, retaining every simultaneous interval in ticks and the longest in milliseconds. For each side separately it compares against the smaller of 80 ms or the matched prior duration. The [stream supplement](boundaries.py) uses the actual hand digest, pause and retained cut, omitting lookahead. Local compressed records and detailed boundary ledgers live under local/round055/trials.

```sh
D=pretrain/round055/trials
P=local/round055/player-f064816d40a2
.venv/bin/python -IB "$D/run55.py" "$P" 95d31be01ff55228a41f21bf22d17be493f66c6fa055c0afc652a1912dc9f91e
.venv/bin/python -IB "$D/audit55.py" "$P"
.venv/bin/python -IB "$D/boundaries.py" "$P"
```
