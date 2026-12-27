# Fresh ordinary performances

**R044 kept all 34 original directed motions and completed all 80 retained-seventh joins.** The eight new bass patterns span seven minor keys and four meters. Each has one new seed, both local V/v arrivals and both keyboards. Four patterns repeat twice, four three times, each with a tonic finish. We excluded exact interval transpositions of 82 earlier designs before inference. The six corrected readings came from just two patterns, C minor 4/4 and D minor 2/4.

| Prespecified measure | R042 | R044 |
| --- | ---: | ---: |
| Physically verified calls | 32 | 32 |
| Complete readings | 26 | 32 |
| Correct written joins | 66 / 80 | 80 / 80 |
| Literal continuous sevenths | 74 / 80 | 80 / 80 |
| Exact original return / terminal motions | 25 / 9 | 25 / 9 |
| Correct joins with 80 ms full support on both sides | 58 | 70 |
| Every join reaches 80 ms in a reading | 20 | 24 |
| Right-hand attacks | 3,466 | 3,384 |

No reader rejected a call. Each marked motion must preserve role, rank and register and have both physical release and attack at its written seam. Both native and independent join checks found misses at indices 4–7 and 24–25 in R042. The other 26 schedules, including fingering, stayed identical. On the six repaired calls, 908→826 upper attacks included 458 removed and 376 added by tick and pitch. All six kept the earlier attacks, lower assignments and clock before the first missed approach, with seven earlier releases changed. Two kept the full clock and bass. Eleven of 14 corrected joins met 80 ms with the same crossing key overlapping the complete grip and bass. The other three, all local v in C minor, reached 15.974, 0 and 0 ms on the shorter side.

## Post hoc attribution

After freezing the primary result we ran R043 only on those six changed calls. It already completed all 18 joins but lost seven of their ten original motions. R044 restored five turnaround and two terminal motions. Indices 4 and 6 recovered two turnarounds apiece. Index 24 recovered one turnaround and one terminal leading tone. Index 25 recovered a descending terminal 64→62. Indices 5 and 7 stayed identical to R043. On these six R043→R044 yielded 12→15 supported joins and 824→826 upper attacks. This comparison isolates changed behavior through emitted schedules. The capture omitted the internal backward-search trace.

## Reproduce

From the repository root with extracted players and zip files in place, run the following commands. The initial harness import shadowed the player's replay module. All 64 attempts failed at that same check before returning any readings. We retained diagnostics locally, fixed only the driver import, and reran every frozen request. Each corrected harness call used one seed without retries. No listening test was conducted.

```sh
t=pretrain/round044/unseen
.venv/bin/python -IB "$t/design.py"
.venv/bin/python -IB "$t/run.py"
.venv/bin/python -IB "$t/results.py"
.venv/bin/python -IB "$t/specificity.py"
```
