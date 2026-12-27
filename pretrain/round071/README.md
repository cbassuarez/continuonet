# R071 · Answering an earlier beat

[Current player and listening examples](../round075/README.md) · [The score study](../round070/README.md) · [Transfer plan](hand/TRANSFER.md)

If a two-bar bass returns in 3/4, the upper hand may recall how it moved on the corresponding beat eight or sixteen bass attacks ago. A little neighbor can answer a moving pulse. A hand that would have continued may instead let its keys ring. This is one decision inside the ordinary reader. The recent estimate uses 20 coefficients. The extra evidence from the earlier beat uses 24. Both sets use eight-bit weights.

## What reaches the fingers

The first attempt biased the ordinary entry options. It changed **none of 128** rendered exercises. A spread can look busy by onset count even when all its keys soon sound together. [The revised observer](hand/PLACEMENT.md) groups early attacks only when they overlap. [The response](respond71.py) uses the difference in predicted activity once, at the first eligible invitation. A new neighbor must fit a real scale degree, endpoint and available finger. The pulse test checks what arrived in the MIDI. Earlier notes, lower hand, sustained obligations, the clock and the closing plan must survive. A failed attempt retains the original reading.

This implementation uses the development spelling of a lone sharp. Its earlier G bass in C minor requested C. [R073](../round073/README.md) and [R075](../round075/README.md) correct it to B natural. Use these earlier runs to study the decision mechanism. Use R075 for fresh Play.

| Test | Observed |
|---|---|
| [Development](hand/pilot.json) | 85 of 128 readings had a match. One of nine proposed changes passed. |
| [Eight blocks of 64](hand/transfer.json) | 447 eligible beats in 292 readings. Of 65 proposals, 15 added motion and 11 withdrew it. No failed readings. |
| [Return after a committed hand](hand/pairs.json) | Over 96 new receiver seeds each, 61 shared an eight-attack opportunity and 33 a sixteen-attack opportunity. Seven and two respectively had isolated changes. The source cues had already been selected. |
| [Transfer to the left hand](../round075/hand/handoff071.json) | Both warnings from the earlier right-hand test are D4–C4 resolutions. C4 is played by the left thumb over C3 on finger 5. |

The [boundary audit](hand/boundary.json) found that a short physical trace loses some eligible phrase history. It also found missing type checks. [R072](../round072/README.md) addresses both.

## Precision and calibration

[Work-level estimates](hand/law71.json) · [Actual rendering comparison](hand/precision.json) · [Cost](hand/cost.json)

| Estimate | Held-work loss | Brier | Ten-bin calibration error | Disagreeing pulse decisions / 421 | Changed MIDI / 512 |
|---|---:|---:|---:|---:|---:|
| Recent | .46332 | .14995 | .04334 | | |
| Matched, full | .39715 | .12696 | .07795 | 0 | 0 |
| Matched, 8-bit | .39638 | .12669 | .08069 | 0 | 0 |
| Matched, 4-bit | .42231 | .13559 | .04831 | 15 | 2 |

Loss and Brier improve on the recent estimate. The ten-bin calibration estimate worsens. The coupling identity holds if the initial performance rate equals the estimated probability. This is unverified in generated continuo. The 4-bit version changes 12 decisions about whether, where or how to intervene. Neither audible disagreement changed the final half cadence or tonic release.

On 447 observed inputs the median two-score calculation took 5.60, 5.56 and 5.27 microseconds for full, eight and four bits. The corresponding compact JSON payloads occupied 938, 216 and 181 bytes. Python tuple memory was 1,720, 1,696 and 912 bytes. These timings cover two small predictors. They exclude the hand solver, instrument and worker startup. The fitted representation does not imply packed arithmetic throughout the player.

Reproduction commands and archive checks are in the [R075 guide](../round075/REPRODUCE.md). No study here uses either listening reference as data or a target.
