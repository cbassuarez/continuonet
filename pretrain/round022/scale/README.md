# R022 • Data, capacity and precision in the cadence predictor

**Spend the next increment on independent repertoire. Keep the 923-parameter predictor for now.** The larger fits missed the predeclared development criterion. Quantization passed the numerical screen at every width. The separate native replay below preserved each final MIDI file while changing some internal probabilities.

This was a [bounded experiment](PLAN.md) on the [cadence study's](../cadence/README.md) written-motion decision. A larger inventory here means more of the 247 previously available training groups. No new scores were acquired. All scaling comparisons use the same 3,503 descending-semitone parts across 63 development works. No test or transfer windows were expanded, no checkpoint was retuned, and no changes were applied to the player.

## What grew

| Training work groups | 923 parameters | 9,203 parameters | 92,003 parameters | 923 with full-budget repeats |
|---:|---:|---:|---:|---:|
| 3 | .5614 | .5514 | .5537 | 1.5374 |
| 25 | .4635 | .4667 | .4641 | .4976 |
| 247 | .3963 | .3991 | .4097 | — |

These are means across two seeds of equal-work development log loss in nats. Lower is better. The two draws of three works provided 1,458 and 1,685 broader pairs, then 370 and 386 semitone pairs. At 25 works the draws supplied 10,164 and 9,558 broader pairs, then 3,006 and 2,240 semitone pairs. At 247 works they provided 94,470 broader and 26,805 semitone pairs.

* **Volume versus diversity.** The repeat control trained on exactly as many windows and optimizer updates as the full inventory. With three repeated works, training loss fell to .0290 and .0458, yet development loss rose to 1.6231 and 1.4516. The full inventory at this width gave train–development gaps of .0339 and .0305. One of the two 25-work repeats narrowly beat its natural-budget counterpart (.4584 versus .4636). Neither beat the full inventory.
* **Means conceal reversals.** At 247 works, width 200 improved 37 and 36 of 63 works yet lost on mean loss. Both draws suffered the largest reversal on a Schütz work. Width 2000 improved 26 and 24, with the largest loss on the same *Ut queant laxis* group in both draws. Individual development works and the nested training inventories are preserved in [work-loss.json](work-loss.json) and [results.json](results.json).
* **Scope.** The network has a single hidden layer with 20, 200 or 2,000 units. The prescribed square-root learning-rate scaling, different optimizer steps across natural budgets, corpus composition, seed and number of epochs all limit inference. At full scale the wider models' gaps changed little. The strongest evidence for overfitting came from duplication. Two seeds and three sizes do not identify an asymptotic scaling law.

## What can be quantized

Inference uses symmetric signed eight-bit weights scaled per output, floating biases and tanh. W8A8 additionally quantizes inputs and hidden activations to fixed ranges, accumulating the matrix products in 32-bit integers. Raw byte counts include per-output scales and floating biases. They exclude container overhead, runtime, and all the rest of ContinuoNet.

| Width | FP32 → W8 array bytes | W8 changed winners by seed | W8A8 changed winners by seed |
|---:|---:|---:|---:|
| 20 | 3,692 → 1,084 | 5 / 3 | 4 / 7 |
| 200 | 36,812 → 10,624 | 0 / 1 | 1 / 6 |
| 2,000 | 368,012 → 106,024 | 2 / 1 | 6 / 4 |

Each count has denominator 3,503. The maximum individual probability change for W8A8 at width 20 reached .0348, despite a mean below .0024. A sampled downstream action can change even when the top class stays fixed.

A separate width-20 run computed float32 gradients, added the previous step's residual, passed each tensor through symmetric int8 quantization and restored it before the float32 AdamW update. Its development losses were .3988 and .3911 versus .4006 and .3919. The gradient round-trip error in adaptation was 1.25% and 1.31% in relative L2. Float32 master weights, optimizer, arithmetic and residual buffers remain. The simulation provides no speed, energy or total training memory claim.

## Verification

The run recorded four train and development checkpoints per stage, full-inventory weight hashes, work-level losses, numerical gradients, float32 agreement and independent precision comparisons. The replay checked eight saved model pairs using a second implementation with wide integer accumulation. The two task-specific subclass flags in the shared dataset structure are unused in this sweep. Its primary analysis is the complete descending-semitone group.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round022/scale
.venv/bin/python -B "$D/run.py"
.venv/bin/python -B "$D/check.py" --replay
```

The archives and environment are those of the [existing score study](../../specials/CADENCE-SOURCES.md). Saved arrays reside under `local/round022/scale`. Without the local archives or arrays, `check.py` alone checks the committed counts, means, update budgets, membership and thresholds.

## Does arithmetic change the played ending?

The [frozen replay](REPLAY-PLAN.md) used the **actual adapted R022 weights**, SHA-256 starting `c13cfe2f9795`, packaged in the native player `a950d858826f`. It exercised the same 33 engineering cases as the [cadence bank](../cadence/playback.json), including the two accepted A♭–G comparisons. Each case ran under the original float64 inference, a float32 cast, W8 and W8A8. Quantization occurred only in memory and in an isolated array archive. All package file hashes were checked before and after.

| Arithmetic | Mean absolute probability change | Largest change | Changed top class among 46 offered rank rows | Changed logged choice probabilities among 28 decisions | Changed final MIDI among 33 cases |
|---|---:|---:|---:|---:|---:|
| Float32 | 0.000000034 | 0.000000127 | 0 | 0 | 0 |
| W8 | .002879 | .011100 | 2 | 22 | 0 |
| W8A8 | .003921 | .020919 | 0 | 22 | 0 |

The [results](replay.json) include 132 validated native runs. Fourteen cases reached the entry or rank decision. The 28 calls included 84 voice rows, of which 46 had an available proposal. Probability differences in the first two columns cover all 84 rows. Entry and rank can evaluate the same context twice. The largest-probability class is a diagnostic. The player uses a bounded bias and sampled choices, which agreed across all four arms. Neither the proposed MIDI before postflight nor the 11 declines changed. Both the B♮ and B♭ arrivals retained the accepted alteration to the F line.

For all 811 events per arm, decoded notes, hand, tempo, bass and exact scheduling tuples reconstructed with the site's clock and octave registration agreed. These cases have no additional solo or rest edits. This measures native output and the inputs to the sampler. Browser waveform equality, unheard seeds and listening preference remain open. The unchanged sample decisions in a small reused bank do not establish general interchangeability.

To replay the built checkpoint with the same thread settings

```sh
.venv/bin/python -IB pretrain/round022/scale/replay.py local/round022/player-a950d858826f
```
