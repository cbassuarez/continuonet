# Can the rest of the hand stay fixed?

The R040 proposal function found **67 eligible contours in 66 slots of 59 R039 readings**. All 67 could replace the proposed key in the MIDI while keeping the other contacts, conductor, early grip, held root and all written seventh joins. With every other finger and silent transfer also fixed, **30** allowed a pitch-ordered adjacent fingering. Of those, **23** kept the original principal finger.

[Every proposal and finger count](fixed.csv) · [Totals](fixed.json) · [Plan](FROZEN_PLAN.md)

| Replacement fingers | Exact internal dates, 26 | Shifted dates, 41 | All 67 | Requests with a solution | Verified paths |
|---|---:|---:|---:|---:|---:|
| Adjacent, original principal finger | 9 | 14 | 23 | 23 | 23 |
| Adjacent, any starting finger | 10 | 20 | 30 | 26 | 39 |
| Any excursion, original finger at every return | 17 | 27 | 44 | 40 | 97 |
| Original outer fingers only | 17 | 27 | 44 | 40 | 173 |
| Any verified fingers on the replacement | 18 | 30 | 48 | 42 | 516 |

Each row counts candidate contours. Rows overlap. The second row covers 29 distinct positions. Exact and shifted timings cover 10 and 18 requests respectively, sharing R035 case 54 and R039 case 95. Only R039 case 95 slot 6 supports both timings, on different voices. By moving voice it admits 6 of 14 proposals on the third and 24 of 53 on the fifth. Allowing any verified path yields between 1 and 72 fingerings on the 48 successful contours, with 21 admitting exactly one. Thirteen successes require reusing a finger across successive pitches. The wider bound includes such choices whenever the R039 travel rules permit them.

## What stayed fixed

Each alternative starts from a separate copy of the ordinary corrected schedule. Only one third or fifth is divided. The first principal attack and final lift stay exact. Interval displacement, internal attack times, lifts and gaps come from the original projected strikes, with one common shift where required. A shift of zero means the internal dates survive even if the corrected principal has different outer limits or a different octave. Twenty-seven gestures moved later to allow the chord to settle, fourteen earlier to allow the original support and final lift. Each shift is the nearest feasible one in that proposal's window. These groups have different candidates. Their pass rates do not measure the causal effect of shifting.

The test compares all decoded note tuples before and after, including the full bass and later phrase. It requires the same conductor, original grip through the first fifth, and continued bass, root and other moving voice through the returning principal's attack. It checks the complete written joins and key resets. The search varies only the replacement presses, one finger per press, without adding silent substitutions. Every other assignment retains the full original row, including any transfers. R028 case 21, slot 3, fifth, was the sole replacement of a note with an existing transfer. It failed even with newly chosen fingers.

Simultaneous grip constraints ruled out three proposals. Pairwise movement constraints eliminated thirteen more. Three still failed full verification. The solver prunes with necessary contact pairs and checks all remaining assignments with the original whole-piece substitution verifier. It accepted 516 of 1,303 full trials. A separate brute-force check on three short turns and one five-press division tested all 3,500 assignments, including a host transfer and a fixed transfer. The path sets agreed exactly.

## Limits and reproduction

These are exposure-panel mechanical bounds. The snapshots are generated, several share the same score, and a single reading can contribute multiple proposals. The output never goes back through hearing or subsequent native decisions. No repaired take was delivered or promoted. The CSV identifies each source file, zero-based slot, role, rank and proposal ordinal. Each arm column counts verified paths. Examples use right-hand fingers 1–5 in strike order. The complete witness sets and exclusions remain in ignored local/round040/intent/fixed.json.

After the [R039 capture](REPLAY.md), run the two commands in order. The experiment pins the complete sealed [proposal module](../return40.py) and separately verifies the two proposal functions against the original source digest. Scope excludes all new R040 panels.

```sh
.venv/bin/python -IB pretrain/round040/intent/frozen.py
.venv/bin/python -IB pretrain/round040/intent/check_frozen.py
```
