# How early should the final cadence broaden?

**Keep the existing cadence timing. Leave the new adjustment off.** On two held-out harpsichord works a learned delay helped one bass interval before the last attack. R024 already asks for a slightly longer approach, and its existing adjustment performed better on the same clocks. Two intervals before the last attack, the model learned a shortening. It helped one work and hurt the other.

This is a timing study. The [R022 meter study](../../round022/meter/README.md) measured written upper-staff activity and found weaker evidence two events out. Here the observation is the time between two verified bass attacks, including any changes of figures over that bass. The last release never supplies an onset. A return, an interior harmonic goal and a physical end are different events. An endpoint in the score alone cannot tell us that the harmony has come home.

## What was held out

[Plan](PLAN.md) · [parameters](clock.json) · [primary results](checks.json) · [supplemental plan](SUPPLEMENT.md) · [comparators](supplement.json)

Use the complete written scope, current bar offset, meter and adjacent written durations. At bass attack i the only performance inputs are three to eight already closed intervals, in seconds per written quarter. Divide by their local median. A gap or missing measurement resets the history. Fit robust ridge regression in log time on ordinary intervals. A separate signed residual for each of the two terminal positions pools one median per musician within each work, shrunk by one neutral work. The two multipliers are 0.9704 two intervals out and 1.0914 one interval out.

* ACoRD 001–003 supply 7,609 eligible observations. Only 88 approaches and 88 preparations correspond to those three final positions. Seven players give up to five takes each. Work, musician within work and retained observations within musician receive equal weight at their respective levels.
* ACoRD 004 and 005 supply 5,275 eligible observations and two more ending positions. Both compositions have appeared in earlier studies. Their outcomes were held out from this fit. The same musicians recur. The leave-one-musician-out check refits on the first three works only.
* The measured training windows use 2/2 and 3/8. The tests use 4/4 and 2/4. Pulse grouping extrapolates to 6/8. Treatment of compound meter is unsupported by the harpsichord fit. The five terminal motions are root-position fifths. Neither the minor nor the major version of an A-flat to G arrival receives a new timing rule from these works.

Mean absolute log-period errors are lower when the timing is closer. The final two columns show individual-player improvements over the meter clock and coverage of a symmetric band based on the training set's 80th percentile of absolute residuals.

| Work | Intervals left | Takes | Local median | Duration clock | Meter clock | Add residual | Players better | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 004 | 2 | 25 | .1108 | .1184 | .1050 | .1206 | 1/6 | 67.5% |
| 005 | 2 | 29 | .1142 | .1132 | .1116 | .1049 | 6/7 | 80.7% |
| 004 | 1 | 21 | .3252 | .2888 | .2953 | .2567 | 5/7 | 67.9% |
| 005 | 1 | 30 | .1571 | .1872 | .1923 | .1250 | 6/7 | 100% |

The meter clock alone improved over the duration clock two events out on both works. The signed correction then reversed that gain on 004. Only 1/7 musicians improved two events out when omitted from training, versus 5/7 one event out. The small manually aligned subsets retain the same directions. Across entire performances, shifting the correction two events early improves on the intended profile on 004. Body-wide meter gains also reverse between works. Calibration and position specificity remain uncertain.

## Does it improve what already plays?

After seeing the primary results, isolate the **approach calculation** of R024 cadence11 at terminal authentic strength. Compare the frozen residual and the installed multiplier on identical base clocks. The score supplies the last two stacks. Use the past local median as a substitute for the requested tempo, which is unavailable in these recordings. The timer calculation is the player's own code. This comparison excludes donor choice, gestures, drift repayment and the remainder of the player.

| Work | Base | Unadjusted | New residual | Existing cadence11 |
|---|---|---:|---:|---:|
| 004 | Meter | .2953 | .2567 | **.2517** |
| 005 | Meter | .1923 | .1250 | **.1068** |
| 004 | Median | .3252 | .2785 | **.2634** |
| 005 | Median | .1571 | .1029 | **.0919** |
| 004 | tempo12 clock component | .2898 | .2595 | **.2563** |
| 005 | tempo12 clock component | .1542 | .1011 | **.0908** |

The frozen tempo12 comparator uses its clock-only weights with the same causal normalization. Its original fitting convention used a take median. The newer fit never normalizes by a complete performance. The existing cadence11 multipliers averaged 1.1363 and 1.1263. Stacking a second delay would count the same opportunity twice.

[Raw alignment audit](parity.json) checks the saved runtime against independently reconstructed prefixes from exact MIDI anchors. It reproduced 12,592 eligible estimates to 1e-12 log units. It withheld 292 additional body forecasts because the next pair of intervals crosses a rest. The MR05 source screens spans outside 0.16–2.5 seconds per quarter. Restoring all positive anchored periods in the held works increased usable approaches from 51 to 66 and preparations from 54 to 67. The existing approach still wins both comparisons. The preparation result still splits. Alignment and inclusion are retrospective. Neither supplies features to a live decision.

## Returns and stops

ACoRD contains no explicit written repeats in these five bass parts. The earlier occurrences of a four-event pitch-duration pattern offer a weaker control. On 005, adding the approach delay at 278 such observations from ten later sites worsened error from .1286 to .1706. No such group qualified on 004. At earlier sites near written silence the same misplaced delay worsened error on both works.

The following independent checks use only ASAP timing annotations and metadata. No piano observation trained the clock.

* In 166 aligned Bach performances over 29 BWV groups, the pulse leading to the **last annotation** favored a delay in 29 groups. Error fell from .7288 to .6422, yet only 7.0% lay within the nominal 80% band. A delay two beats earlier also helped 26 groups. The learned preparation shortening lost in all 29. A last annotation can occur after the final attack. This large change does not identify the correct bass interval.
* [Return protocol](RETURNS.md) and [results](returns.json) contrast jumps back to previously mapped measures with the **last annotated downbeat** of the same performance. Of 27 aligned performances with repeated measure numbers, 14 had split or unclear mappings, three changed meter and three lacked a regular final grid. Seven remained with ten identifiable returns in five work groups by Beethoven, Chopin and Haydn. The delay helped 4/5 groups at the final downbeat and 2/5 at returns. Equal-weight error was .1337 with neither delay, .1179 with both and .1132 with a final-only delay. The final pulse was broader relative to the local clock in just 3/5 groups. Different musical material, a different instrument and possible post-attack annotations limit transfer.

A clean test still needs independently aligned repeat and terminal performances of the same cadence on continuo instruments. Preserve separate approaches, the last struck bass and the later release.

## Portable observer and actual playback

The standard-library observer uses [closing24.py](closing24.py) and the adjacent [clock.json](clock.json). Supply the **complete expanded** written plan. A truncated streaming request would mislabel its last bass as the end. A numeric bar length is marked as a quarter-count fallback. An explicit signature retains the difference between 3/4 and 6/8.

```python
from pretrain.round024.closing import closing24

plan = closing24.score(p)
estimate = closing24.predict(plan, i, periods)
```

Supply exactly i preceding seconds-per-quarter measurements. Use None for an unavailable interval. The forecast, baseline and empirical band are in seconds per quarter. The score identifies positions before a repeat, across silence and at the final onset. Those positions and insufficient histories abstain. The only proposed player multiplier, preparation_factor, remains 1.0 everywhere. The forecast is an absolute diagnostic estimate. Do not multiply it into a playing clock.

[Existing R024 replay](replay.json) verifies 121 bass events and 796 decoded contacts in nine readings of archive dc853f33e869. There were 79 available timing comparisons, no failed seeds and no changed MIDI. All seven earlier probes retained their R023 digests. The short A-flat major and minor cases and short 3.12 lacked three prior intervals, while full 3.12 and 5.1c supplied them. Two-pass probes included a separate finish. Both events immediately ahead of each of four returns abstained. In the matched 3/4 and 6/8 tests the last two emitted quarter periods were identical at .6770 and .8780 seconds. The observer's estimates differed. Agreement with an existing reading has no listening or release status.

## Reproduce locally

Use the pinned authorized inputs and the existing extracted player. Scripts write only the local fit and the listed evidence. The fit, held scoring and supplement are separate steps.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round024/closing
.venv/bin/python -B "$D/fit.py" fit
.venv/bin/python -B "$D/fit.py" evaluate
.venv/bin/python -B "$D/supplement.py"
.venv/bin/python -B "$D/returns.py"
.venv/bin/python -B "$D/verify.py"
.venv/bin/python -B "$D/replay.py"
.venv/bin/python -B "$D/test_closing24.py"
```

[ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) supplies the aligned performance evidence. This adaptation derives normalized timing features, model weights and evaluation statistics. See the [project credits](../../../player/SOURCES.md) and [license](../../../player/ACoRD-LICENSE.txt). [ASAP](https://github.com/fosfrancesco/asap-dataset) by Francesco Foscarin, Andrew McLeod, Philippe Rigaux, Florent Jacquemard and Masahiko Sakai, ISMIR 2020, pp. 534–541, supplies separate timing and mapping statistics. Both sources and the adaptations here use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). No recordings, musical scores or extracted note sequences are distributed here.
