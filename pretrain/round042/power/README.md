# Which earlier observations help?

**Longer histories lower the log loss for predicting central upper attacks. The particular earlier activity flag has no consistent advantage.** Keep an automatic echo experimental. Compare any automatic player proposal to the same draw with older activity neutralized, preserving written rhythm and actual timing. No eligible repeated position in these held performances directly tests the proposed transfer.

[Plan](PLAN.md) · [Aggregate evidence](results.json) · [Extraction](rows.py) · [Comparisons](report.py)

## Measured prediction

Replayed the R041 archive's R027 signed-byte weights with the original R026 summary regression. The target is a fresh attack at MIDI 48 or above, at least four semitones above the bass, at or after both 145 ms and 20% of the measured bass interval and before 80%. This can include a broken chord or ordinary voice movement. Neither hand identity nor ornament type is annotated. Only completed observations enter the correction. A missing or split position clears its history.

ACoRD has 175 takes. The original training split covers 5,712 opportunities across works 1–3. Work 4 was used for development and work 5 for test. Both have been analyzed before. Musicians recur across splits. Each work gives equal weight to each eligible musician and then to their rows. Lower natural-log loss is better.

| Model or control | Work 4, 957 rows at 36 positions | Work 5, 1,917 rows at 67 positions |
|---|---:|---:|
| Training prevalence, no history | .65784 | .64269 |
| Frozen recent regression with pace and four flags | .59936 | .52832 |
| Frozen summary alone | .54128 | .48923 |
| Summary and recurrence restarted four events ago | .51105 | .47467 |
| Full recurrence | .46949 | .46559 |
| Neutralize all recurrent activity | .47045 | .45873 |
| Neutralize only activity older than four | .47192 | .45996 |
| Reverse just the older flags | .46973 | .46548 |

Full beats restart at four for five of seven musicians on each work. Its mean predictions of .184 and .205 fall short of observed .296 and .286. Five-bin calibration errors are .111 and .082, falling to .101 and .063 when older flags are neutralized. In the last five rows only the recurrence changes. The fixed summary already includes pace, recent activity, earlier activity rate and any R025 matched cue. Neutralizing a bit supplies its centered zero while retaining the timing, duration and beat inputs. The incremental gain cannot be assigned to timing alone. The native transfer splits the correction across plain and ornament logits. These measured probabilities concern the original regression task and do not calibrate that choice.

## Which lag?

Require unbroken single-figure history with shared measured bass anchors. In full mode the score is identical whether passed 8 or 16. The lag selects which flag to mask. The following comparison leaves other inputs and intervening observations fixed.

| Work and lag | Eligible rows | Positions | Players | Full | Mask one flag | Mask all recurrent flags |
|---|---:|---:|---:|---:|---:|---:|
| 4 at 8 | 548 | 22 | 6 | .51419 | .51375 | .51142 |
| 5 at 8 | 688 | 26 | 6 | .49981 | .49411 | .48632 |
| 4 at 16 | 48 | 2 | 5 | .63546 | .63001 | .61200 |
| 5 at 16 | 0 | 0 | 0 | — | — | — |

* On the same 48 rows, masking eight gives .64410. Masking sixteen gives .63001. Across manually aligned eight-step windows alone, masking worsens work 4 by .00360 on 110 rows and improves work 5 by .00317 on 150 rows.
* Replace only the old flag with each other eligible take from the same player, work and position. Average the other takes' individual losses for each target. In the 48 and 47 player-position groups with varying flags at eight, actual beats donor by .01127 on work 4 but loses by .00470 on work 5. Only 2/6 and 3/6 musicians benefit. At sixteen there are seven variable groups on work 4 and actual loses by .00392. Repeated takes and overlapping windows cannot serve as independent trials.
* No window matches both endpoints in bass, duration, meter, offset and figures. Even just equal bass pitch class, equal supported duration (half, one or two quarters), meter and pulse/downbeat type finds zero. At eight there are 99 work 4 rows matching duration and meter/beat type alone and 159 work 5 rows matching bass pitch alone. On the latter full .51781 trails masked .51378. The R025 nearest matching bass, duration and metrical type at lags 8–64 supplies 375 and 824 candidates, but only 44 and zero survive continuous history. The 44 come from two work 4 positions at lag ten. These endpoint checks do not establish a repeated cycle, free entry or unprotected slot.
* **Supplemental window check** after reading the R042 proposal. Truncating to eight and sixteen preceding positions gives .48369 and .46978 on work 4, .46861 and .46559 on work 5. Only 24 rows at one work 4 position exceed sixteen. On the 48 shared rows the sixteen-event cap gives .64237, with .65139 masking eight and .63729 masking sixteen. A supplemental score-only R025 regression without history gives .73798 and .63337 overall. Its original fitting population covers matched opportunities only.

## Reproduce

From the repository root with the pinned local archive, licensed sources and prior studies available, run in order.

```sh
.venv/bin/python -IB pretrain/round042/power/rows.py
.venv/bin/python -IB pretrain/round042/power/report.py
```

The extractor checks sealed files, split sizes, prior matches and neutral controls. The report checks the R027 probabilities on both works in aggregate (log loss, Brier, calibration and prediction mean within 1e-11) and R030 contiguous, manual and variable-group counts. Positive paired gain means lower loss for the full recurrence. All source identities and per-take predictions stay in ignored local storage. No fitting or reader changes.

These statistics adapt [ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), under [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). See the [project credits](../../../player/SOURCES.md).
