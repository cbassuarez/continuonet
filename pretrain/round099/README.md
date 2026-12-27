# R099 · What does rounding change?

[Criteria](PLAN.md) · [Training manifest](training.json) · [Comparison](comparison.json) · [Warm CPU timings](latency.json)

The selected [R098 pulse predictor](../round098/README.md) has 8,320 learned values. A single float32 copy occupies 33,280 bytes. The selected [eight-bit encoding](pulse99.json) uses 9,200 bytes with per-output scales and floating biases, or 12,547 bytes in the transport format. Inference restores float32 arrays and keeps a 128-byte hidden state. CPU decoding and NumPy measurements do not establish a speedup or reduced live array size in the browser.

| Precision experiment | Changed top rhythm among 6,027 |
|---|---:|
| Float16 storage | 0 |
| Eight-bit storage | 7 |
| Four-bit storage | 199 |
| Eight-bit training gradient, floating storage | 19 |
| Eight-bit training gradient, eight-bit storage | 20 |
| Round the gradient between recurrent steps to eight bits | 5 |
| Round weights, updates' gradients and gradients between steps, store at eight bits | 32 |

Rounding the gradients used full-precision accumulations, optimizer state and master weights. The [19 comparisons](comparison.json) also cover quantization-aware training, half-precision operands, four-bit error feedback and repeated precision combinations. The smallest passing payload with the fewest changed top decisions came from rounding after training. The [ordinary player study](../round100/README.md) checks transfer separately.

Use the same local fit as R098, then run `train99.py` and `assess99.py` with the single-thread repository Python and `-IB`.
