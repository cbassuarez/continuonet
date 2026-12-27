# What the earlier right hand actually struck

Of **488 plain nonterminal reserved arrivals**, 332 had measurable pitch movement within at least one original upper voice. They came from 220 readings. A non-basic label identifies 333 arrivals. Counting at least three right-hand attacks identifies 421, including 89 with no such movement.

[Per-position table](sites.csv) · [Counts](results.json) · [Capture and replay instructions](REPLAY.md) · [Plan](PLAN.md)

## Coverage

All 384 ordinary R039 requests reproduced. Every initial MIDI matched the ground planner's recorded source. Each final MIDI and finger assignment fingerprint matched the earlier R039 evidence. Both streams matched the corresponding actions and passed substitution verification. The snapshot is the complete input to ground planning, after any earlier stages. Two requests had already used recovery. Neither contributed a reserved arrival.

Of 1,008 written seventh joins, the solver selected reservations on 603 positions in 272 readings. Of these, 498 were nonterminal. Ten retained other upper activity. The remaining 488 had exactly two basic right-hand attacks, a tied root and the complete written right-hand grip sounding one fifth into the destination. They span 270 readings.

| Observed in the original arrival | All 488 plain arrivals | 365 also passing the earlier R038 entry check |
|---|---:|---:|
| Any attack beyond place, spread or resolution | 333 | 253 |
| At least three key attacks, including simultaneous notes | 421 | 319 |
| At least three distinct attack times | 391 | 301 |
| At least two different pitches in the same rank | 332 | 252 |
| A moving rank with at least three strikes | 272 | 205 |
| Reversal of direction in one rank | 261 | 196 |
| Consecutive A–B–A strikes in one rank | 253 | 191 |
| A–B–A with a one- or two-semitone departure | 222 | 167 |
| Same stepwise return anchored on the final third or fifth in that exact rank and octave | 76 | 58 |

At the 332 moving positions there were 432 moving rank sequences with 105 distinct pitch paths after subtracting the first pitch, or 57 distinct sequences of step directions. Ninety positions had multiple moving ranks. The 332 include 291 originally faulty and 41 originally clean arrivals. By exposed panel, moving positions among plain arrivals were 112/148 on R028, 61/106 on R035, 75/118 on R038, and 84/116 on R039.

## Interpreting the measurements

Each projected strike had to match a unique original key and attack tick. A held note crossing the boundary contributes no attack. Rank means the player's projected voice at the source, which may differ from the eventual destination voice. No moving pitch sequence was synthesized from a predicted endpoint or from different ranks. The one extra label-only example, R028 request 38 slot 3, had two division labels but only one attack per rank. Of the other plain positions without motion, 88 had three or more basic attacks and 67 had fewer than three.

The R038 entry check excluded 120 committed lines, two pre-existing omissions and one early bass release among plain positions. One projected rank in R035 request 66 slot 5 had overlapping notes. This position also had a second moving rank without overlap, and the entry check excluded the committed line. Every moving sequence in the entry-passing subset had distinct, non-overlapping contacts. Passing this check establishes only the starting conditions. No new gesture, fingering search or restoration was attempted.

The table uses zero-based request and destination indices. The `mode` column names the selected solver path for the reading. The `faulty` flag applies to that join in the original plan. The `step` and `exact_moving` columns describe consecutive local triples even within longer sequences. Multiple entries can share the same request, seed, contour or ground. These figures describe generated R039 activity on the four previously exposed panels. They provide no independent evidence of period practice, human preference or feasibility of replaying an old gesture on the final grip.

A [separate frozen-schedule comparison](FROZEN.md) checks all 67 proposals against the unchanged surrounding notes and finger assignments.
