# Ordinary R036 against the R034 stress panel

**288 accepted, 284 identical MIDI and fingerings, four expected changes.** All requests preserved the written score, clock, registration, left-hand contacts and assignments, 28 closing signs, five extensions and the one promised support. All 21,776 actual contacts passed key and finger checks.

| Held seventh above A2 in C♯ minor | R034 | R036 |
|---|---:|---:|
| G♯ major arrival | 39/48 | 47/48 |
| G♯ minor arrival | 47/48 | 47/48 |

All 94 held joins also passed the exact rank, duration, bass and early third checks. The two unchanged harpsichord exceptions are 243 and 265. Both reattack the seventh at the first arrival, and 265 also misses the ranked descent.

The four organ readings at indices 255, 259, 261 and 263 match the [R035 trial](../../round035/results.json) MIDI and both of its registered holds. They share a ground and seed and yield two distinct schedules. G♯3 holds across tick 5760 and G♯4 across 13440. Both statements have C♯4 descending to B♯3 and F♯4 to D♯4 in their respective ranks. Both landing pitches sound at the early probe.

Each trace correctly identifies the editable cutoff at 2880 and the approach at 3840. All 22 locked assignments per reading agree with R034, including full releases and any transfers. Only the A3 attacked exactly at 2880 changes before the approach. It lifts at 3794 instead of 3797. The later playing changes too. R035 saved MIDI and a count of earlier assignment changes. The test verifies the new fingers directly against the physical solver and checks the immutable portion against R034.

[Plan](PLAN.md) · [Results and remaining misses](results.json) · [Original observations](../../round034/stress/README.md)

Run from the repository root with the original local R034 schedules and the R036 archive beside its extracted player. The single process writes per-request fingerprints under `local/round036/controls/`. This offline regression covers previously seen material. It excludes streaming and listening judgments.

```sh
.venv/bin/python -IB pretrain/round036/controls/run.py local/round036/player-cda27cae649a
```
