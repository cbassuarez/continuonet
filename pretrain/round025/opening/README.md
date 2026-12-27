# How a player spreads three keys

A player's earlier touch predicts the next opening better than the last four positions. Another take by the same musician can do nearly as well. **Keep the decision experimental.** On the actual keyboard, the recent and full histories selected the same five changes. There is no evidence here that a longer opening history made those changes.

[Plan](PLAN.md) · [Fit and exclusions](metrics.json) · [Alternate takes and quantization](control.json) · [Playing](panel.json) · [Two keys and a held inner voice](../pairs/README.md)

## What was fitted

Reuse the [credited ACoRD extraction](../../round022/gesture/README.md), 175 takes by seven players on five works. Compact, ascending, descending and irregular attacks are four separate outcomes. The 3,435 training groups come from works 1–3. The remaining 2,271 belong to two works previously evaluated on R022. These are repeated observations of only five works. The measurements infer upper gestures from aligned MIDI, without direct finger labels.

The first fit sees written duration, preceding quarter period and downbeat. The next adds the last opening within four bass attacks. A third uses earlier openings within that same window and the last uses the whole prefix as well. Each window contributes rates, widths and a residual against the clock model, with three observations of shrinkage. The ridge multinomial fits give equal weight to work, performer, take and eligible group in order. There is no lookup of player or title during generation.

| Earlier information | Work 4 loss | Work 5 loss |
|---|---:|---:|
| R022 history | .6566 | .6258 |
| Clock | .6375 | .6309 |
| Last | .6271 | .6036 |
| Recent | .6161 | .5924 |
| Entire prefix | .5754 | .5270 |
| Different player | .7591 | .7560 |
| Same player, neighboring take | .6007 | .5236 |
| Same recent events, older ones from neighboring take | .5963 | .5219 |

Loss is four-class cross-entropy in nats. The combined gain over recent is .1201 with each performer excluded from training. Conditional rising versus compact loss on the shared-player split falls from .4851 to .4470 and from .4094 to .3404. Conditional ten-bin calibration error is .0390 and .0566. Hiding just the opening eight events ago increases loss in both supported subsets. At sixteen the effect reverses in work 4. The other-take result on work 5 suggests stable individual touch. A memory of this particular performance is harder to establish.

Quantizing the four weight matrices by row, including float64 scales, took 312 bytes at eight bits and 220 at four against 1,472 in double. After unpacking, 2 and 38 of the 2,271 shared threshold draws changed, and 5 and 42 modal classes changed. These are model decisions on measured examples, without checking eligibility to play. The compact storage comparison excludes JSON, labels and other runtime data. The archive uses full precision.

## Playing the opening

The guard permits three fresh keys, all originally compact or rising, on a free harpsichord chord. Keep the same pitches, bass, earliest attack and releases. A rise uses two equal gaps spanning the training median of 125 ms. A carried or resolving note, quiet slot, earlier binding commitment, prior physical intervention, or an unsuccessful trial at the keybed rules it out. After local retries the player remeasures only committed contacts. The final MIDI independently reconstructs each prior observation and verifies the proposed attack ticks.

Of 72 requests, 70 yielded a source. The passive trace preserved all 70 performances and their fingering. Eight openings qualified. Both history modes changed five readings. No earlier contact or finger changed. Later timing changed on all five and the longer example also changed later grips and bass-hand actions. The [original](http://127.0.0.1:8774/listen/opening-original) and [rising](http://127.0.0.1:8774/listen/opening-up) replay of seed 71104 use a common clock, bass hand and grips. They demonstrate a selectable opening at the start. For a genuine intervention on an earlier gesture see the [return study](../returns/README.md).

Run from the project root with the R022 study data in place. The fit and measurement scripts use the project environment. Keep numerical threads at one.

~~~sh
D=pretrain/round025/opening
.venv/bin/python -IB "$D/learn.py"
.venv/bin/python -IB "$D/control.py"
.venv/bin/python -IB "$D/panel.py" local/round025/player-1acd560c21ab
~~~

The [source credits](../../../player/SOURCES.md) and [ACoRD license](../../../player/ACoRD-LICENSE.txt) apply. No original recordings are redistributed.
