# R075 · Memory across two hands and two cuts

[Play locally](http://127.0.0.1:8821/labs/continuonet/) · [Extra motion](../../local/round075/continuonet-r075-answer.wav) · [Leaving room](../../local/round075/continuonet-r075-space.wav) · [Earlier experiment](../round073/README.md)

Listen to the same returning bass after two different memories. In the first comparison one response adds B flat, C, B flat. In the second a run of B flat, C, D, B flat yields to the held sound. The two inputs share the immediately preceding passage. These examples use an earlier cue selected for the experiment. [All 64 receiver draws](../round073/hand/chain-752001-32.json) include changes that did not isolate the earlier cue.

## What survives a handoff

The [forty consecutive joins](hand/evict75.py) span four runs, including organ, a changed rate and a switch to compound time. A new two-bar segment is committed each time. A separate reconstruction checks the last 16 eligible bass attacks against the compact stored memory, including the reset at the meter change. A [left-hand check](hand/handoff075.json) confirms two D4 to C4 motions. The right hand lets the left thumb take C4 while the little finger has C3.

Five unseeded parts in [ordinary playback](stream.json) produced 194 key contacts and 41 staff frames. Reissuing the requests with the same prior state through the [bridge](joined.json) matched their pitch, onset, release and registration to within 0.000001 seconds. The history reached 16 entries after the second part. The 14 available matches kept the first decision. The clips above show cases where memory actually changed the response.

## Quantizing the returning beat

The [precision test](hand/precision.json) uses the trained memory component inside the reader. It counts 426 ranked inputs across 512 draws. The comparison with the recent-only estimate uses equally weighted source works.

| Weights | Log loss | Calibration error | Changed ranks vs float | Different MIDI |
|---|---:|---:|---:|---:|
| Recent only | 0.46332 | 0.04334 | — | — |
| Float | 0.39715 | 0.07795 | 0 | 0 |
| Signed 8 bit | 0.39638 | 0.08069 | 0 | 0 |
| Signed 4 bit | 0.42231 | 0.04831 | 16 | 5 |

The 8-bit result kept all observed choices and lost calibration relative to recent memory alone. Four bits altered 13 decisions. This is an inference test for that component. It gives no precision guarantee for other components or their gradients.

## Written figures

[All 315 spelling comparisons](../round073/hand/letters075.json) agree with the expected third. Expand a sharp or flat to a natural third when it cancels the signature. Keep already unambiguous shorthand. This preserved [all 400 earlier readings](regression.json), including their written form. One difference between shorthand and expanded spelling remained in the [512-case study](hand/shorthand.json). [R078](../round078/README.md) traces its effect on the ornament decision.

[Fresh UI checks](fresh.json) cover eight ordinary requests. [Sampled comparisons](sound.json) also include the controlled pairs. The production site is unchanged.
