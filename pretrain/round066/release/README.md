# How many notes of a broken chord keep sounding?

A keyboard can describe the same three attacks as a moving line or let all three strings ring together. [Listen to a single changed release](../../../local/round066/continuonet-r066-isolated.wav). The second pass starts at 2.33 seconds.

## Evidence

The local ACoRD performance archive by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) supplies the key timings. [Credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt) apply to the derived research. Both recordings supplied for listening are excluded from extraction, fitting and evaluation.

[Contact screen](PLAN.md) · [Pair counts](inventory.json) · [Grouping rules](GATHER.md) · [Three strokes](groups.json) · [Fit criteria](LOCK.md)

The first screen visits 16,122 undivided bass spans. With a 24 ms window for simultaneous attacks, 62 of 3,342 pairs of fresh groups allowed 24 ms of silence after the newest group. Only seven had every earlier upper key up for that long. In 148 of 149 pairs starting with a joined attack, at least one key from that group remained down 12 ms into the next attack. These data support overlapping strokes. There is little evidence here about when to lift the whole hand for a return brush.

The next screen uses consecutive clean single attacks over one bass. Each gap is 63–236 ms, each interval at most nine semitones. For three distinct pitches within an octave the label asks whether all three still sound 32 ms after the last arrives. All 219 compact straight two-skip examples in the fitting works rise. 218 keep the grip. The downward case splits 21 of 21 on 004 and two of six on 005. The reader only applies this fit to rising skips.

## Prediction and transfer

[Training](trained.json) · [Cross-work and performer checks](tests.json) · [Signed coefficients](ring66.json)

| Work | Grips | Constant | Two skips | Geometry | Geometry at 8 bits | Include timing at 8 bits |
|---|---:|---:|---:|---:|---:|---:|
| 001–003 fit | 341 | .662 | .304 | .198 | .198 | .118 |
| 004 | 353 | .511 | .294 | .256 | .257 | .309 |
| 005 | 160 | .591 | .317 | .260 | .260 | .199 |

Log loss with works equally weighted and players equally weighted within work. Lower is better. The geometry model uses the intervals, direction, turns and returns. Including timing wins on training and 005 but hurts 004. The geometry result also passes after excluding the test player from training, and at 12 and 36 ms group boundaries. Windows can overlap. Five works give a narrow transfer test, and neither this fit nor its checks establish a general historical rate for these gestures.

For the 186 fast ascending examples in training the lower decile of shared key-down time by work is 341.718, 443.594 and 530.417 ms. Use the median of those three values as a ceiling in an ongoing roll. The native hand may need to leave much sooner. The 93 and 34 ms shorter trials are implementation choices. The reader does not learn to copy the duration of an entire ending.

The secondary experiment on the central key alone is retained in the report. The player only uses the model of the complete grip.
