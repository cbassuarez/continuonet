# Timing predicts some of the next-bass residual

**Timing alone had the lowest held error.** It beat the training mean on nine of ten bass shapes. Pitch improved the training fit and worsened the held result. The larger model failed the [prespecified comparison](PLAN.md) with timing. Take the timing estimate forward for a genuinely external replication only. No player changed.

The target is `attack.vsNext` from the site's harpsichord render. It measures the difference between the plain and ornamented mixes relative to the contribution of the next bass during its first 150 ms. A larger dB value can also reflect a weaker following attack. Residual level cannot establish perceptual clarity, musical quality, a masking threshold or permission to play a turn automatically.

## Cross-fitted results in dB

| Predictor | Training MAE | Held MAE | Gap | Held RMSE | Bias | Calibration slope |
|---|---:|---:|---:|---:|---:|---:|
| Training mean | 3.38 | 3.63 | .25 | 4.50 | .00 | — |
| Return and gap duration | 1.79 | 2.13 | .34 | 2.58 | −.10 | 1.06 |
| Duration and pitch | 1.57 | 2.74 | 1.17 | 3.41 | +.18 | .78 |
| Training labels shuffled | 2.95 | 4.14 | 1.19 | 5.17 | −.49 | −1.13 |

Training MAE averages the ten weighted fits against their own training labels. Bias is prediction minus observation. The calibration regression fits observations to held predictions with equal total weight per shape. Timing has a +.54 dB intercept and a maximum individual error of 5.40 dB. The training mean is constant within each fold. Its pooled slope of −9 follows algebraically from leaving out one of ten equally weighted means, so it has no useful calibration interpretation.

| Shape ID | Rows | Mean MAE | Timing MAE | Timing and pitch MAE |
|---:|---:|---:|---:|---:|
| 0 | 7 | 3.51 | 1.63 | 1.00 |
| 1 | 7 | 4.82 | 1.26 | 1.16 |
| 2 | 2 | 7.32 | 4.30 | 6.77 |
| 3 | 11 | 1.44 | 3.56 | 4.68 |
| 4 | 6 | 3.09 | 1.39 | 1.57 |
| 5 | 8 | 5.25 | 3.67 | 3.24 |
| 6 | 7 | 2.64 | 1.28 | 1.48 |
| 7 | 7 | 1.48 | 1.00 | 3.57 |
| 8 | 9 | 3.20 | 1.43 | 1.19 |
| 9 | 2 | 3.48 | 1.76 | 2.75 |

The 66 matched sites represent 38 jobs, 57 distinct input tuples and ten shapes, including two represented by only two sites each. No job or exact input tuple crossed a held boundary. All standardization used only the nine training shapes for that fold. The only inputs were return and gap milliseconds, principal and following MIDI keys, lower step size and absolute interval to the next bass. Both regressions use the same fixed ridge penalty of .2. The full model won only four shapes against timing. On shape 3 both lost to the mean. This selected set spans returns of 364–1,146 ms and gaps of 4–289 ms. Results do not establish generalization to different keyboards, samples, tunings, room settings or playing styles.

## Reproduction and external interface

Run `.venv/bin/python -IB pretrain/round047/predict/study.py` from the repository root. [Results](results.json) preserve the input and code digests, shape definitions, exclusions, held predictions, training metrics and paired reversals. The only dataset read is [signals.json](../acoustic/signals.json), SHA256 `b5294dbd914f461511fb3410f7b5807ad7ec98d254cb2ae4e7e766eaa253a6fd`.

For independent verification keep [residual47.py](residual47.py) beside [residual47.json](residual47.json). The latter is the frozen all-record fit exported after cross-fitting, SHA256 `c35b5a623945f17ef8b2bb976035070c97235f4bc1e4b52d92dbaed047db3509`. The interface accepts only scheduled metadata. `inspect(record)` returns all three estimates and flags marginal extrapolation. For a timing-only estimate request that arm explicitly.

```python
from residual47 import inspect, predict
report = inspect(record)
db = predict(record["returnMs"], record["gapMs"], record["m"],
             record["aux"], record["following"], arm="timing")
```
