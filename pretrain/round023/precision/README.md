# Integer gradients for bass articulation

The [arithmetic check](PLAN.md) uses the [four-release diagnostic](../bass/README.md). All 9,034 training observations, ridge, normalization and bin definitions are shared. The full-precision reference uses BFGS. The two matched training runs use 240 full-batch Adam steps. In one of them the standardized features and weighted output errors are rounded to signed int8 with a scale per column. NumPy widens both operands to int32 **before** multiplication and accumulation, avoiding int8 wraparound. Their product, after rescaling, supplies the weight gradient. The regularizer, probabilities, optimizer and master parameters stay floating point.

| Training and inference | Work 004 log loss | Work 005 log loss | Changes in most likely bin vs floating Adam |
|---|---:|---:|---:|
| Reference fit | 1.309761 | 1.390132 | See [checks](checks.json) |
| Floating Adam | 1.309763 | 1.390133 | 0 / 0 |
| Quantized gradient | 1.309578 | 1.390051 | 6 / 1 |
| Quantized gradient and inference | 1.310156 | 1.390662 | 5 / 6 |

Both integer variants met the .001 loss and short-forecast tolerances on each full work. With each evaluation musician absent from training, quantized inference **missed** on 004 (+.001421 nats vs floating Adam). Two individual musicians on 004 and four on 005 exceeded at least one tolerance. Musician 8627 lost .00952 and .00565 nats respectively. The gradient-only trial stayed within both disjoint aggregate limits and missed for 1809 on 004. These works were already examined. Retain floating inference for the diagnostic. No playback change or speed claim follows.

All 140 sampled integer sums agreed with arbitrary-precision products. The worst possible full-batch magnitude is 145,709,386. Central differences for the floating gradient agreed to 4.1e−11. Quantization affected the gradient at both ends of training, with relative error rising from .032 to .236 as the gradient shrank. Portable [inference](infer.py) using the [integer coefficients](q8.json) round-tripped all 16,122 examples from disk to 2.3e−16 maximum probability difference.

Run from the repository root with the [bass study inputs](../bass/PLAN.md).

~~~sh
VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -IB pretrain/round023/precision/fit_precision.py
~~~

The adaptations of ACoRD by Štefunko, Chiruthapudi, Cancino-Chacón and Hajič jr. retain the [credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../../player/ACoRD-LICENSE.txt).
