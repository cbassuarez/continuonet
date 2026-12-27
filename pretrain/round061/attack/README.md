# Does the preceding spread teach the next?

**Keep the existing touch profile.** The previous sweep failed the transfer test, and direction reversals missed the minimum count. Two rises over one sustained key with the same two moving pitches remain a composed exercise. No fitted weights exported or player changes.

## Consecutive bass attacks

The [plan](PLAN.md) fixes nonanticipating groups of two or three fresh upper key strikes within an octave, all down together for ≥32 ms. A spread is strictly directional, ≥48 ms wide and ≥8 ms per step. From 16,122 verified spans there were 4,863 eligible groups. In 1,477 opportunities after a spread, the next window had 443 without an upper strike, 188 singles, 371 early groups, 68 other exclusions, 263 compact groups, seven irregular groups and 137 spreads. These are selected windows. Silence there can include sustained keys.

| Work | Adjacent pairs | First spread | Both spread | Both rise | Reverse |
|---|---:|---:|---:|---:|---:|
| 001–003 | 784 | 213 | 84 | 79 | 4 |
| 004 | 271 | 94 | 26 | 25 | 1 |
| 005 | 325 | 100 | 27 | 23 | 2 |

Among 137 double spreads only 25 lack intervening upper strikes and five have first starts 210–520 ms apart. 93/137 clear all fresh first keys ≥50 ms before the second onset, while 20/137 have some earlier upper partner down through group two. These conditions can overlap. Reversals by split were 16/1/7 allowing anticipation or 4/2/6 under the 24 ms dyad rule, still insufficient.

Double spreads occurred at 7/76 exact fresh pitch repeats, 27/226 single replacements (14/99 by step), 21/259 reductions, 31/258 expansions. Only 1/12 repeated bass pitches compared with 136/1,368 changed. Single-part interpreted harmony gives 10/115 unchanged and 39/877 changed. Divided figures account for another 88/388. These are set comparisons without inferred voice identity.

## Held-work test

Conditional on two valid grips and their unordered pitches. Lower weighted log loss in nats is better. Each work, player within work and take within player is balanced. Works 004 and 005 were previously exposed but held out from fitting.

| Information added | 004 | 005 |
|---|---:|---:|
| Score, pace, target shape and occupancy | .5676 | .5427 |
| Earlier touch profile ending before first grip | .4945 | .4569 |
| Also pitch relation and intervening activity | .4988 | .4676 |
| Also preceding spread, direction and width | .5166 | .4702 |
| Same last row with preceding gesture shuffled | .5081 | .4694 |
| Full model without earlier profile | .6046 | .5628 |

Adding the gesture worsened Brier scores (.1575 to .1643 and .1475 to .1483). Only 2/7 and 3/7 players improved in loss. Excluding each test player from training, loss rose from .5308 to .5453 and .5460 to .5461. After a preceding spread alone it rose from .6324 to .6719 and 1.1567 to 1.2202. Real gestures did beat a same-player, same-site alternate take on matched subsets (188 and 216 pairs). That isolated comparison cannot establish order dependence given the failed ablations. [Results](results.json) include calibration, subset and control tables.

## Did the very same key stay down?

The [contact follow-up](PARTNER.md) matches exact pitch, onset and release across both grips. A re-struck pitch is a new contact. A partner must survive ≥32 ms beyond group two's last attack. MIDI here supplies neither finger nor hand identity.

* **Within one undivided bass**, 128 pairs passed among 6,966 spans ≥650 ms. Of 22 double spreads, 20 share no fresh pitch and none have full lift. Of 21 upward pairs (5 players, 5 works, 18 positions), none retains a contact from before the first grip. Six keep one first-grip key, eight keep two and seven keep three. This screen can split a single long roll. Just two have one stationary and two moving keys per group. Both change moving pitches, with the partner middle then lower in one and upper in both in the other. Only one of those two clears 48 ms on the first two moving keys alone.
* **Across bass attacks**, none of the 127 upward pairs (5 players, 4 works, 59 positions) retains a contact from before the first grip. Five keep a first-grip key. Just one has exactly one partner and two moving keys per group, lower then middle, with different moving pitches and intervening strikes.
* Irrespective of direction, exactly one **already down** partner plus two fresh keys on each side occurs twice within one bass (both lower, one player) and 21 times across bass (13 middle, five lower, three upper, two players). None repeats both moving pitches. With a **new** partner from the first grip, exact repeated moving pitches occur three times within one bass (two upper and one lower held, three players, two works) and seven times across bass (five upper, one middle and one lower, three players, five works). None rises twice.
* Requiring identical moving keys, one partner, no intervening strikes, ≥50 ms direct resets and 210–760 ms first starts leaves three within and three across. At ≤520 ms, two and zero survive. No double rise under either alternate screen.

### Measured timing

Milliseconds at the 10th / 50th / 90th percentiles. Width covers each full group. Reset measures previous release to direct same-key reattack without an intervening strike on that pitch. The repeated dyad rows include any held partners. Their observations overlap the broader rows.

| Group | Pairs | First width | Second width | Start spacing | Reset (keys) |
|---|---:|---|---|---|---|
| Within one bass, both rise | 21 | 89/126/157 | 81/149/176 | 213/236/280 | insufficient (1) |
| Across bass, both rise | 127 | 61/104/157 | 68/106/159 | 1203/1673/2590 | 118/248/1053 (79) |
| Within one bass, same dyad | 10 | 3/25/79 | 2/5/30 | 374/491/575 | 60/122/207 (20) |
| Across bass, same dyad | 21 | 3/8/102 | 4/15/80 | 496/1127/1743 | 100/228/688 (33) |

Within one bass 12/63 dyad pairs rise twice, but 0/10 with identical pitches. Across bass these counts are 48/376 and 5/21, with intervening strikes in all five exact rises. Both exact dyad sets span five players and four works. Leaving one work out at a time, median spacing for the broad rising groups ranges 235–249 ms within and 1376–1767 ms across. For exact dyad repeats the ranges are 437–532 ms within and 1044–1179 ms across, with median resets 82–191 ms and 219–246 ms respectively. See [contact tables](partner.json) for group sizes, moving-only widths, seam gaps and omitted-work results. No reliable reset distribution for the proposed double rise.

## Reproduce

From repository root with the existing authorized archive and alignments, run in order.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -IB pretrain/round061/attack/forecast.py
.venv/bin/python -IB pretrain/round061/attack/partner.py
.venv/bin/python -IB pretrain/round061/attack/check.py
```

Derived timing and classification aggregates from Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr., ACoRD (2025). [Credits and source](../../../player/SOURCES.md), [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). Only local data used. Five works and seven players limit generalization. Adjacent groups, different takes, the within-bass screen and previous studies reuse observations.
