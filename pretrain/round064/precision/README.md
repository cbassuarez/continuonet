# What rounding changes at the keyboard

[Protocol](PLAN.md) · [Stored weights](training.json) · [Calibration and predictions](scores.json) · [Nine performances](contacts.json) · [76 more rolls](plate.json)

The player uses the selected [relative motion model](../line/README.md). These additional comparisons were carried out after model selection. Each of the eight conditions runs the same player and changes only the forecast in a test process. Every row uses the same 515 parameters or an independent fit with that architecture and schedule. The first four rows describe one fit at four storage precisions.

| Representation | Packed bytes | Other works, loss | Other composers, loss | Different top choices in 5,070 | Changed performances of 9 | Changed lead attacks |
|---|---:|---:|---:|---:|---:|---:|
| Float64 | 4,120 | .87276 | .82355 | 0 | 0 | 0 |
| Float16 | 1,030 | .87276 | .82356 | 0 | 0 | 0 |
| Signed byte | 555 | .87290 | .82301 | 29 | 0 | 0 |
| Signed four bits | 298 | .91886 | .89061 | 535 | 8 | 48 |
| Rounded forward activations and 16-bit weights | 1,030 | .87276 | .82352 | 0 | 0 | 0 |
| Byte-aware training | 555 | .87299 | .82437 | 17 | 2 | 8 |
| Four-bit-aware training | 298 | .88855 | .86563 | 508 | 7 | 75 |
| Rounded gradients and byte weights | 555 | .87154 | .82356 | 38 | 0 | 0 |

Even the four-bit cases kept the bass, registration, release obligations, ending choice, simultaneous attacks and timing on these nine. Rerunning every roll in the final [ordinary draw](../move/draw3.json) with the reference weights exposed a cost hidden in the nine examples. Three of 76 performances changed under signed-byte storage. Nine of 6,330 lead attacks differed, with no differences in the measured harmonic targets, partner attacks, timing, bass or other left-hand notes.

The loss is the mean of work-level cross entropies in nats. Calibration uses the top-class confidence in ten equal-width bins with equal total weight per work. Against .03051 for full precision, the signed-byte error was .02987. Its three-class Brier score was .52147 versus .52128. Four-bit-aware training recovered some predictive power but lost more of the exact played choices than direct rounding on this small sample.

Sizes include the five double-precision scales and per-tensor nibble padding. All eight binaries round-trip. The shipped signed values are in a 5,694-byte JSON file for portability. The raw packing result does not describe that file or the whole checkpoint. Decoded matrices all occupy 4,120 bytes. [Uncached CPU time](timing.json) for a single eight-movement forecast was about 35 microseconds in each condition, measured on the same 128 distinct histories over nine rotating trials. The deployed reader also caches answers. [Training times](training-time.json) reflect a NumPy simulation, with straight-through parameter updates for the quantization-aware fits. Optimizer state and master weights remain floating point. No inference or training speedup was established.
