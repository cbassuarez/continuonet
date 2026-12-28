# R165 native speed study

**Leave the release unchanged.** Across 40 confirmation requests the simpler ornament test saved 11.74 ms in 20,571.47 ms of warm wall time (0.057%). Short exercises slowed by 0.62% in aggregate and long exercises improved by 0.27%. The benefit is too small and inconsistent to justify a release patch. The earlier pair of contour caches also failed to save time overall.

## What changed

The compact release staging code read sealed parent ZIP `148e2c6cee226f148d0ed897449a0a308776179058c7251424d779447c817c7e`. On eight long exercises, cProfile attributed 278 ms of 9,495 ms to 37,315 calls to `ornament11.family`. The profiler itself adds overhead. The function checks whether any prefix of length four or more repeats with period two. A longer qualifying prefix must also have a qualifying first four entries, so the first two equality checks suffice. `prefix.install(player)` applies only that substitution to an unsealed compact staging copy with the original file digest.

The two classifiers agreed on all 488,281 sequences of lengths zero through eight over integer steps −2 through 2, including the preexisting empty-input exception. Across 72 paired generated requests (4,996 actions), verified MIDI, registered playback schedule and evidence digests matched on every solve. The schedule uses the player's clock, pitch, attack, release, registration, bass and duration.

## Timing evidence

| Set | Requests | Wall time, parent → candidate | Median paired saving | Pooled CPU saving |
| --- | ---: | ---: | ---: | ---: |
| Development, 76824–76855 | 32 | 15,789.22 → 15,766.60 ms | 1.70% | 0.27% |
| Confirmation, 76856–76895 | 40 | 20,571.47 → 20,559.73 ms | 0.77% | 0.64% |

Each score and seed warmed the ordinary `reader.chains` path before four timed solves in ABBA or BAAB order. Each arm ran twice. The paired statistic compares the two totals for a request. Verification and explicit pre-call garbage collection were outside the timer. The final two development requests ran after an interruption with the same 440 staging files, checked byte for byte. Confirmation used fresh seeds on the same four original exercises with organ and harpsichord. These measurements cover warm native Python on this machine only.

## Reproduce

From this directory, run the following commands with the project Python. Re-running refreshes local measurements. `prefix-*.json` stores individual digests, timings and summaries. Variant 0 is the parent. `development*.json` without the prefix covers the rejected classifier caches.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
py=../../.venv/bin/python
"$py" -IB hotspots.py
"$py" -IB compare_prefix.py
"$py" -IB compare_prefix.py --confirm
```
