# R029 · Can fresh seeds replace preparation?

**Keep the prepared entrance.** On 60 later jobs with identical incoming state digests, the retry strategy accepted 28 using 129 proposals. The planner accepted 60 using 133. On the 28 both accepted, retries needed 18 extra pauses (628 ms total), and the planner needed 11 (385 ms). Median measured all-key gaps were 27.76 and 17.22 ms respectively. Earlier choices had changed the incoming state at six more jointly attempted joins.

## Coverage and cost

The [frozen panel](../verify.json) has 48 three-job chains with 96 requested joins and 48 requested seventh arrivals. [Retry seeds](seeds.json) were frozen before consulting planner results. Every chain starts with one ordinary job. After each accepted prefix the rival tries the original next job, then up to two fresh seeds in order. Only a failure unlocks a retry. The first failure that exhausts the budget ends a chain. Caps one and two are exact truncations of the same sequential traces.

| Strategy | Complete chains | Jobs accepted / reached | Joins | Seventh arrivals | Proposals | Timed seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original only | 10 | 73 / 111 | 26 | 24 | 111 | 9.79 |
| One retry | 12 | 77 / 113 | 30 | 24 | 151 | 13.24 |
| Two retries | 13 | 79 / 114 | 32 | 24 | 188 | 16.95 |
| Same-seed planner | 48 | 144 / 144 | 96 | 48 | 259 | 22.05 |

With two retries, harpsichord completed 6/24 and organ 7/24. The planner completed 24/24 on each. The rival completed all eight `turn` chains, three `minor`, one `skip`, one `arch`, zero `major` and zero `climb`. One chain stopped at the first job, 28 after one acceptance and six after two. All five accepted reseeds changed the incoming job's left hand and tempo compared with its original. All reported counts retain the first failure and the 30 unreached jobs.

Of 109 rival proposal refusals, 84 had incompatible entrance guides, 15 missed promised resolutions, nine had incomplete retained sevenths and one found no physical witness within 80 ms. These are first failures in judge order. The rival reached 37 distinct jobs requesting sevenths and accepted seven major and 17 minor arrivals. It discharged seven directed promises and left 39 outstanding in stopped chains. The planner discharged 80 promises and accepted 24 major and 24 minor arrivals. Changing earlier accepted content can change the number owed. No accepted join skipped a due destination.

Across all joins, the rival inserted 21 pauses (786 ms, maximum 80 ms) and the planner inserted 49 (1,864 ms, maximum 74 ms). Elapsed time from the last key release to first new attack also includes original articulation, so actual gaps reached 119.11 and 109.68 ms. These measurements concern the full keyboard and exclude acoustic decay. See the [matched comparisons](results.json) for equal sets of jobs.

Proposals count outer reader calls, including failed modes. The planner used 144 winning mode calls, 61 failed ordinary and five failed near calls, and 49 extra support attempts including ten successes. A proposal may run multiple internal solves. The rival and planner cost 1.65 and 1.80 proposals per reached job. Restricting both arms to the same 114 reached jobs gives 188 and 195 proposals and 16.95 and 17.15 seconds. A single serial run timed reading and judging, excluding process startup, independent replay checks and reporting. These costs are descriptive. This comparison tests the fixed retry budget, without establishing an optimum over possible seeds, equal maximum search depth or perceptual quality.

## Replay

[run.py](run.py) loads only the pinned seal. The rival uses the standard uncontinued reader, then `join29.judge(..., projection=None)` with its native `contact29.solve` and retained state. This permits incoming fingering changes and the bounded whole-keyboard pause. Only the native planner can revoice or postpone support. Every accepted prefix undergoes an independent full keyboard scan, finger and substitution verification, exact onset and release clock comparison, retained-seventh check and directed target check. Every original proposal reproduced its baseline MIDI digest. All 144 planner jobs reproduced the existing verification's chosen MIDI, timing, refusals, modes and complete witness digest.

Run from the repository root. The two arms use separate serial processes. The [trace](trace.json) contains every used seed, disposition, MIDI digest, accepted state digest and measured gap. Ignored local reports retain individual runtimes and full witness hashes. No player files were edited.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=pretrain/round029/rival
.venv/bin/python -IB "$d/run.py" rival &&
.venv/bin/python -IB "$d/run.py" planner &&
.venv/bin/python -IB "$d/report.py" &&
.venv/bin/python -IB "$d/test_rival.py"
```
