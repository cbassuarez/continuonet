# What remains of a bass turn at the next attack?

**Across 66 matched pairs the residual was a median 7.38 dB below the contribution of the next bass.** In the closest case it was only 0.35 dB lower. The ordinary mix and the mix with a turn differ for several reasons, including the shortened original principal and the repeated principal. This is a measurement of that total difference. It cannot determine whether a listener finds the bass muddy.

[Listen to two extremes](../../../local/round047/acoustic/continuonet-bass.wav) of the 12 pairs isolated through the earlier public R046 request. Each plays the sustained bass and then the turn with the gain unchanged. At 3.81 seconds the A2 follows a D3–C3–D3 figure. At 7.61 seconds the B♭2 follows the same three pitches with a much shorter rest before it. [The R047 comparison](../README.md#listen) adds a previously refused gesture and the highest relative residual.

## Measurement

[The plan](PLAN.md) uses the 12 isolated R046 pairs and another 54 that R046 could isolate only by applying its existing turn on the finished ordinary plan. The R047 public reader has since reproduced [all 66](../replay/README.md) from the written inputs. They cover 38 readings, 12 normalized positions and ten distinct bass patterns. None is a human label. The protected or refused examples cannot provide comparable altered recordings.

The [renderer](render.mjs) calls the site's harpsichord in a stereo offline audio context at 44.1 kHz. It uses native schedule times and plays the entire prefix with the recorded samples, releases, both room stages and compression. For plain and turned performances P and T it also renders P₀ and T₀ with the *next* principal omitted. The difference is measured in the first 150 ms of that principal. The main result is ten times the base-ten logarithm of the energy of P − T divided by the mean energy of P − P₀ and T − T₀. The following bass therefore sets the reference level. Removing a note also changes the response of the compressor. The interaction energy relative to the two attack contributions had a median of −31.23 dB. The omitted-note renders are measurement controls only.

| [Measured group](summary.json) | Pairs | Bass patterns | Residual vs next bass, min / median / max dB |
|---|---:|---:|---:|
| All | 66 | 10 | −16.22 / −7.38 / −0.35 |
| Previously isolated | 12 | 5 | −15.86 / −6.46 / −3.09 |
| Additional clean plans | 54 | 10 | −16.22 / −7.48 / −0.35 |
| One event before the approach | 26 | 4 | −15.79 / −7.05 / −2.61 |
| Other events | 40 | 6 | −16.22 / −7.48 / −0.35 |

The median across the ten pattern medians is −7.79 dB. In the next 150 ms the median over pairs is −14.89 dB relative to the bass contribution. Using the entire mix as the reference, the median is −12.24 dB at the first attack and −37.60 dB at the start of the following bass position. Timing varies across examples. The decay curve is not a comparison at one common elapsed duration.

**Noise check.** An initial run stopped on a before-turn peak above .00001 full scale. The rerun kept every example, measured the signal before the host separately from the first 20 ms of the host and saved the [complete diagnostics](signals.json). Four examples exceeded the first peak check, with a maximum of .00002365. Before the host, total difference energy relative to the mix never exceeded −119.83 dB. Replaying the turned take gave a difference no higher than −129.61 dB relative to its attack window. The strongest following-bass contrast is consequently far above render noise. The instruments were not level adjusted to hide it.

## Forecast on new bass lines

The [locked training experiment](../predict/README.md) found that return duration and the gap to the next note were the most reliable predictors on held patterns. The [new transfer panel](../transfer/README.md) supplied three isolated gestures on two new patterns. All three entered [a separate render](external.json). The two A minor jobs had identical inputs to the predictor, so they count as one pattern in the errors below.

| Input | Observed dB | Training mean | Timing | Timing and pitch |
|---|---:|---:|---:|---:|
| C minor, v | −12.91 | −7.11 | −11.18 | −12.41 |
| A minor, V and v | −4.29 | −7.11 | −5.47 | −7.05 |
| Mean absolute error, two patterns | | 4.31 | 1.46 | 1.64 |

The [two-predictor comparison](forecast.json) is very small. The A minor following note and leap are outside the pitch training range. Waiting longer after the last bass release may be worth hearing in a controlled study. Neither predictor sets an audibility threshold, changes the weights in the player or authorizes an ornament.

## Reproduce

Start with the [matched playback files](../contact/README.md), the two loopback players, the new [transfer](../transfer/README.md) and the local site checkout. The timing study uses exact captured input bytes. Independent renders can have small numerical differences. Keep an independent run separate when comparing hashes.

~~~sh
A=pretrain/round047/acoustic
node "$A/render.mjs" 8795
.venv/bin/python -IB "$A/summary.py"
# Use the training commands in ../predict/README.md on the frozen signals.
.venv/bin/python -IB "$A/external.py" local/round047/player-03ffe500868c
node "$A/external.mjs" 8796
.venv/bin/python -IB "$A/check_predictions.py"
~~~
