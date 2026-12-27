# Prospective challenge for the R046 lead-in

**The extended search ran on two new readings and corrected both.** All 29 previously correct readings kept their exact playback and assignments. Each reader declined the same remaining request. This panel deliberately targets the local harmonies of earlier failures and is separate from the general R046 transfer.

| Measure | R045 | R046 |
| --- | ---: | ---: |
| Submitted / played | 32 / 31 | 32 / 31 |
| Complete joins and all promised destinations, per submitted request | 29 / 32 | 31 / 32 |
| Required joins / unavailable | 96 / 3 | 96 / 3 |
| Correct joins among delivered positions | 91 / 93 | 93 / 93 |
| Original literal marked motions | 47 / 47 | 47 / 47 |
| Promised gestures reaching the correct rank and key on time | 249 / 251 | 252 / 252 |
| Full grips overlapping the crossing key for 80 ms on both sides | 85 / 93 | 87 / 93 |
| Every join reaches 80 ms among played readings | 25 / 31 | 26 / 31 |

The eight new interval sequences exclude transpositions of 112 earlier patterns. Each has one fresh seed, two local third qualities and both keyboards. Every V/v resolves to a tonic. Four patterns put a complete tonic chord before the 763. Four use a mediant triad and an eighth-note arrival. The changes both occurred in this latter group on major V, harpsichord. All 45 played eighths already sounded the exact third by tick 96 in R045, so the challenge demonstrates no new gain in that timing criterion.

- **20, G minor 2/4**. R045 struck MIDI 60 at slots 5 and 12 but promised it in rank 1, where the guide assigned 62. R046 withdrew both promises and created a valid arrival on MIDI 67 in rank 2 at slot 5. The intended grips stayed fixed.
- **28, D minor 6/8**. The second and third returns gained continuous sevenths. Their shorter sides reached 405.541 and 343.528 ms of simultaneous support. Before slot 25 the preparation changed from [72,77,81] to [60,65,69], the 763 from [74,79,81] to [67,69,74], and the following V and i stayed fixed. A formerly valid rank-0 gesture to 74 at tick 27360 disappeared. Across the panel 248 previous valid promises survived and four new ones were played.
- **30, D minor 6/8, organ**. Both builds declined. The first coverage check found 16.67% on slot 20, below 20%, and the correction still missed coverage. No replacement seed or exclusion.

Every played pair preserved clock, lower assignments, registration and marked cadences. All three earlier R045 turns survived. Across the two changed readings right-hand attacks rose from 253 to 262. Matching exact pitch and onset counts 96 removals and 105 additions. Contacts changed in 31 positions, including 21 with changed pitch sequences. These were fresh complete plans. The challenge cannot establish prevalence, preservation across interrupted playback or listener preference.

## Reproduce

Run sequentially from the repository root with the two sealed zip files and extracted players present. No other panel is regenerated. The report includes all failures, written bounds, physical marks, prior gestures and movement costs. The ignored comparison contains the slot records.

```sh
t=pretrain/round046/challenge
.venv/bin/python -IB "$t/design.py"
.venv/bin/python -IB "$t/prospect.py" round045/player-6dd3c984d187
.venv/bin/python -IB "$t/prospect.py" round046/player-6c38808a3485
.venv/bin/python -IB "$t/analysis46.py"
```
