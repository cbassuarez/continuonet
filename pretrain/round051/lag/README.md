# Which return distances have evidence?

**Longer performance history helps predict central upper activity. The evidence does not identify a special six- or seven-event echo.** Neither held work has even one matching written endpoint at those distances. At seven, centering the selected activity flag improves prediction on both works. At six it helps on one and hurts on the other. Treat any extension to new ground lengths as a transfer experiment. No new cue strength or lag preference is supported.

[Locked question](PLAN.md) · [Reanalysis](lag51.py) · [All counts and paired diagnostics](results.json) · [Checks](check.py)

## A measured interval is different from a returning ground

Count a window when the target and the preceding *d* measured bass intervals are all single-figure and consecutive with shared alignment anchors. Each table cell gives **measured windows / distinct written positions with a matching endpoint**. The latter require equal bass pitch, written duration of ½, 1 or 2 quarters, meter, exact beat offset and figures. The first count covers all durations to reproduce the earlier regression population. Windows overlap across distances and include repeated takes. A dash means no available window.

| Distance | 1 fit | 2 fit | 3 fit | 4 development | 5 test |
|---:|---:|---:|---:|---:|---:|
| 4 | 2,135 / 1 | 1,388 / 7 | 2,189 / 0 | 957 / 0 | 1,917 / 1 |
| 5 | 2,033 / 1 | 1,191 / 0 | 2,097 / 2 | 805 / 0 | 1,531 / 0 |
| 6 | 1,936 / 0 | 1,002 / 1 | 2,006 / 0 | 716 / 0 | 1,227 / 0 |
| 7 | 1,843 / 0 | 823 / 3 | 1,917 / 4 | 630 / 0 | 941 / 0 |
| 8 | 1,762 / 3 | 678 / 0 | 1,832 / 2 | 548 / 0 | 688 / 0 |
| 9 | 1,688 / 0 | 616 / 0 | 1,753 / 2 | 466 / 0 | 497 / 0 |
| 10 | 1,616 / 0 | 555 / 0 | 1,676 / 0 | 384 / 1 | 310 / 0 |
| 11 | 1,546 / 0 | 494 / 1 | 1,600 / 0 | 306 / 0 | 154 / 0 |
| 12 | 1,476 / 0 | 437 / 0 | 1,525 / 0 | 229 / 0 | 50 / 0 |
| 13 | 1,407 / 0 | 381 / 0 | 1,453 / 1 | 182 / 0 | 25 / 0 |
| 14 | 1,339 / 2 | 353 / 0 | 1,383 / 1 | 136 / 0 | — |
| 15 | 1,273 / 0 | 325 / 0 | 1,315 / 0 | 92 / 0 | — |
| 16 | 1,210 / 2 | 298 / 0 | 1,249 / 0 | 48 / 0 | — |

The single six-back endpoint in training accounts for 27 windows in work 2. At seven, 87 windows in work 2 and 120 in work 3 have matching endpoints. In 58 and 90, respectively, at least the preceding position matches too. These are matching suffixes ending at the current score event. Neither distance has a full second block. The only position with two complete matching blocks in **any** work and distance occurs at four in work 2, observed in 26 takes. Even before checking the quality of performance alignments, neither held written score contains a two-position match ending at an eligible target for any tested distance.

There are two isolated held matches. Work 4 has one ten-back position, observed 20 times across five players. The full model has loss 1.08168 against 1.07330 with that single flag muted. Work 5 has one four-back position, observed 30 times across seven players. The respective losses are .17750 and .17907, with the four-back flag already within the recent four. Just one musician had varying cue activity across the takes there. Neither one-position result establishes a general choice about returns.

## Fixed predictor, measured controls

Reuse the [R026 summary](../../round026/sequence/README.md) on all 8,586 targets in the original 175 takes. Add the [R027 signed-byte recurrence](../../round027/memory27.py) on up to 16 completed observations since the most recent reset. Inputs, output weights and evaluator match the installed R050 files. The current upper activity enters state only after prediction. The measured target is a new upper strike at least four semitones above the bass and at least MIDI 48, at or after both 145 ms and 20% of the measured interval, before 80%. It can include a spread or ordinary movement. The data supply no verified ornament, hand identity or native entry logits.

Scores are natural-log loss, lower is better. Each eligible player has equal weight within the work, with equal row weights within player. The frozen summary contains pace, activity and the earlier R025 cue where present. **Zero** removes just the recurrent term. **Recent** restarts that term four events back. **Mute one** sets only the selected recurrent activity to its centered zero. **Mute older** does so before the last four. **Mute all** keeps written rhythm and measured timing in every recurrent step. These controls never change the fixed summary.

| Work | Distance | Windows / positions | Full | Mute one | Recent | Mute older | Mute all | Zero |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 6 | 716 / 28 | .51110 | .51292 | .57152 | .51428 | .50706 | .60303 |
| 4 | 7 | 630 / 25 | .47014 | .46785 | .53367 | .47379 | .46589 | .56278 |
| 5 | 6 | 1,227 / 45 | .41478 | .41250 | .42818 | .40686 | .41443 | .44779 |
| 5 | 7 | 941 / 35 | .41971 | .41522 | .43502 | .40903 | .41678 | .45695 |

Full beats Recent for 5/6 and 5/6 players on work 4 and 5/7 and 4/7 on work 5. It beats Mute one for 3/6, 2/6, 3/7 and 3/7 respectively. For manually aligned six-back spans only, the direction relative to Mute one reverses on both works. Full Brier error at distances six and seven is .17253 and .15772 on work 4, .13198 and .13450 on work 5. Mean activity predictions of .204–.206 fall short of observed rates of .264–.326. Five-bin calibration errors range from .063 to .121. Distances share observations, so there is no independent trial per window.

**Same-history check.** Require a supported target duration and eight prior consecutive intervals. For these 420 windows in work 4 and 688 in work 5, the full model gives identical predictions at four, six, seven and eight. Changing the distance selects the masked flag in the control only. Work 4 full loss is .62470 against .62633, .62139 and .62400 after masking six, seven or eight. Work 5 full is .49981 against .49381, .49355 and .49411. The six- and seven-window rows in the first table cover different samples, so comparing their full losses cannot select a return length.

## Limits for the reader

The [ordinary R042 gate](../../round042/memory42.py) also requires a local written identity, a free entry, supported length and protection checks before permitting a draw. Its minimum of eight earlier positions and its continuous-history check are separate. A short ground can recur after that minimum. The data do not establish a reason to lower it. The measured score fields cannot certify the reader's local index, harmonic role, unprotected status, actual draw or obligations. Preserve the difference between using the full recurrent estimate when the score returns and claiming that a particular old attack caused the later choice. A new statistical test needs more independently realized repeated grounds across works, with varying earlier activity at the same position. Additional software seeds can exercise the gate but cannot fill these cells.

## Reproduce

The scripts recheck the [R042 readback](../../round042/power/README.md), original split sizes, all 2,874 held baseline probabilities, contiguous support at 8 and 16 across all works, and the cap-16 comparisons there. Results include counts after a target-duration filter, the position-count and depth-eight controls, and paired gains defined as control loss minus full loss. No per-take data are written. No fitting or player changes.

```sh
.venv/bin/python -IB pretrain/round051/lag/lag51.py
.venv/bin/python -IB pretrain/round051/lag/check.py
```

[ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). These derived statistics retain [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). See the [source credits](../../../player/SOURCES.md).
