# How many bits survive contact with the keyboard?

**R027 uses signed bytes rounded after fitting.** Eight-bit quantization-aware training improved average predictive loss and calibration on both evaluation works. It also changed a heard gesture on the same drawing of lots. There is no listener verdict on that change. Rounding the frozen model to bytes retained all tested choices. Four-bit rounding of just the recurrent matrix is a promising compression option, with one changed most-likely class and no changes using the shared random numbers.

[Plan](PLAN.md) · [Training and numeric results](results.json) · [Paired keyboard trials](play.json) · [Reader readback](readback.json)

## What was trained

Keep the [R026](../../round026/sequence/README.md) summary and 16-unit recurrence, with a trainable 432-coefficient correction. The same 5,712 measured upper activity targets on three works drive fitting. Works four and five contain 957 and 1,917 targets. They have appeared repeatedly in this project. A fixed development rule selected step 15 for every variant. Each forward pass used rounded weights for the aware fits, with a straight-through gradient on the floating master. The backward trial also rounded output errors, recurrent adjoints and accumulated gradients. Adam state and the summary stayed in double precision. The mixed grid stores U only in signed nibbles, with W, G and v in bytes.

| Storage and fitting | Bytes | Loss 4 / 5 | Calibration error 4 / 5 | Changed most likely | Changed sampled | Changed guarded MIDI |
|---|---:|---:|---:|---:|---:|---:|
| Double | 3,456 | .46947 / .46560 | .1114 / .0817 | 0 | 0 | 0 |
| Byte after fitting | 464 | .46949 / .46559 | .1114 / .0817 | 0 | 0 | 0 |
| Byte during fitting | 464 | .46761 / .46416 | .1095 / .0792 | 8 | 4 | 1 |
| Byte forward and rounded backward | 464 | .47383 / .46773 | .1155 / .0845 | 11 | 13 | 0 |
| Nibble after fitting | 248 | .47349 / .46869 | .1159 / .0867 | 13 | 15 | 0 |
| Nibble during fitting | 248 | .47447 / .47305 | .1164 / .0927 | 23 | 21 | 0 |
| Mixed after fitting | 336 | .46945 / .46552 | .1114 / .0816 | 1 | 0 | 0 |
| Mixed during fitting | 336 | .47147 / .46763 | .1132 / .0848 | 9 | 8 | 0 |

The two classification columns combine the 2,874 held rows, compared with the same floating model. The final column tests a different decision. Take the 64 R026 player exercises, score the 175 distinct eligible entries, and replay the union of potential draw changes and two stable controls. These 19 trials include an additional position at seed 25151, event 12. One extra attempt there under aware byte and rounded backward training would disturb a protected condition. During-fitting byte quantization also changes the accepted performance at seed 25137, event 20. A movement in model probability alone cannot be counted as a change of notes.

The original R026 comparison protects earlier fingers, notes, releases and left hand. R027 additionally checks every sounding note including crossing releases in named cadence windows and the appended ending. In the floating reference, two of 11 otherwise acceptable changes reach that ending. This leaves nine changes. Applying the same rule to all versions removes the mixed-grid disagreement at seed 25130. Some fixed-clock retries can cause unexpected differences away from the originally inspected draw, as seen on the [fresh panel](../clockcheck.json). The 19 comparisons concern the stated screen on R026, without a claim that all 175 points were rendered in all variants.

## Storage and timing

The actual reader file contains 432 signed bytes and four little-endian 64-bit scales. The unpacked tensors are multiplied in floating point. The archive includes code and other independent weights. At first load, Python tracked 14,510 retained bytes and a 23,015-byte peak in this run. Replaying a scalar prediction and update took a median of about 79 μs here. The NumPy benchmark in [results](results.json) uses an already expanded single-stream array. Measurements depend on CPU contention. None measures an integer kernel or a browser speedup. The archived material recovered all training, development and test logits within 9 × 10⁻¹⁶ of the vector calculation using the same signed bytes, including history resets.

Run from the repository root with the original training inputs and the [R026 sequence study](../../round026/sequence/README.md) already reproduced. The two playback tests do not use any newly fetched recordings.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round027
.venv/bin/python -IB "$D/precision/quant27.py"
.venv/bin/python -IB "$D/precision/play.py" local/round026/player-536b00dd570f
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/precision/readback.py" "$player"
~~~
