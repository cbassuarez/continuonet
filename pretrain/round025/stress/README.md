# A retained seventh after a different preparation

**The frozen retry preserved a seventh in 22 of 30 missed readings.** It left all 162 successful readings intact and abstained on eight misses that would have changed a prior attack. Eleven repairs followed three preparations absent from the earlier development pair. All 22 repairs were at seed 25636. The study shows transfer across preparations at that draw. It cannot establish transfer across draws.

**Recommendation for the experimental reader** — Allow the single existing [guarded retry](../anticipate/anticipate25.py) after the exact “Earlier fingers required” refusal on a missing terminal hold. Preserve every existing veto and the original performance on failure. Keep the call inside the same reader lock. Recheck the installed path before relying on this result in a build. The shared player, weights and UI were untouched.

## What was selected

The [earlier evaluation](../anticipate/README.md) found seven repairs on two related lines. Its additional 168 terminal readings had no remaining faults. This follow-up deliberately targeted a difficult configuration. We [specified the comparison](PLAN.md) and [froze all requests](frozen.json) before running any new readings. No thresholds, scores, weights or seeds were revised after observing outcomes.

The 24 original eight-position bass contours in [designs.py](designs.py) differ from one another and 17 prior contours after ignoring durations and transposition. They share a fast 2/4 setting, Diruta, florid level 1, microtiming, 106 quarter beats per minute and a terminal 763 moving down a semitone. Each has both V and v over the same fifth bass. Each quality appears on both instruments at 25636, then once at a fresh matched seed and once at a fresh arithmetic seed, alternating instruments across designs. The matched draws use proximity of the first five random numbers in the backwards grip sampler among 8,000 seeds. The screen generated no realizations.

These are repeated engineering probes of related exercises. The 192 requests do not estimate prevalence in repertoire.

## Full panel

| Score family | Requests | R024 misses | Repaired | Remaining |
|---|---:|---:|---:|---:|
| Different opening, familiar preparation | 64 | 13 | 11 | 2 |
| Changed preparation | 64 | 8 | 8 | 0 |
| Changed timing or register | 64 | 9 | 3 | 6 |
| Total | 192 | 30 | 22 | 8 |

| Draw selection on the same panel | Requests | R024 misses | Repaired | Remaining |
|---|---:|---:|---:|---:|
| Known difficult seed | 96 | 26 | 22 | 4 |
| Matched fresh seeds | 48 | 4 | 0 | 4 |
| Fixed arithmetic seeds | 48 | 0 | 0 | 0 |

All 192 played. R024 handled 51 directly and 111 with its existing repair. The extra proposal was eligible 22 times and accepted 22 times. Target success rose from 162 to 184. The remaining eight misses all had “Changed earlier attack” and were outside scope. The organ readings of both qualities on `fall` at 35239 and `offbeat` at 37482 lacked the held seventh. Both qualities on both instruments on `offbeat` at 25636 also lacked the descending third and sixth lines. No reading was declined, no prior success changed, and the 170 untouched readings preserved the original MIDI and fingering.

Across the panel, 14 preparations were distinct when comparing the three slots before the arrival by bass distance to goal, duration, role and pitch classes relative to the goal. Five had repairs. Three differed from both development preparations, accounting for `first_inversion` (4), `upper_sixth` (4) and `cross` (3). The other eleven repairs on `arch` (3), `rise` (4) and `answer` (4) show robustness to opening changes. The 22 repairs cover B minor (12) and C minor (10), V (10) and v (12), evenly across instruments.

## What actually changed

[Evaluation](evaluate.py) checked the native ledger and the decoded MIDI. The 22 altered readings preserved 493 earlier or left-hand assignments in full, including three transfer contacts. They preserved clock, registration, bass, earlier voicings, required motions, omissions and quality. The native physical checks and fingering replay passed. Twenty accepted order sets concerned new supports only, one restored only a prior release, and one combined both. These counts describe orders, without attributing causation to individual orders.

An independent [readback](readback.py) of the saved MIDI verified each changed pair by hash, clock and fixed contacts. Each newly sustains an upper key of the goal pitch class through the arriving bass. In the C minor `first_inversion` harpsichord V example, the upper G released at 5.633 s and sounded again at 6.363 s in the [original](../../../local/round025/stress/16c93c3d39a7778cd2a6e74d5be2b923181a7c499411d32710f215a3eb7a8d18.mid). The [retry](../../../local/round025/stress/f451229171c7127fb698736add0c8175780bc2da0cb398de390ffa1b0af6c1b3.mid) sustains it from 4.930 to 7.697 s across G in the bass at 6.350 s. The right-hand gesture changes as well. This verifies a sounding difference in the MIDI. Listener preference and browser playback were outside this test.

## Reproduction

The [results](results.json) and [readback summary](readback.json) bind the scheduled requests, runner and evidence. The runner verifies every manifest entry in local/round024/player-5ac06f1b0ab5 and the original anticipate25 digest. All generated MIDI pairs and the run log stay in ignored local storage. The player's [credits](../../../player/SOURCES.md) and [license](../../../player/ACoRD-LICENSE.txt) apply.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round025/stress
mkdir -p local/round025/stress
.venv/bin/python -IB "$D/designs.py"
.venv/bin/python -IB "$D/evaluate.py"
.venv/bin/python -IB "$D/readback.py"
```
