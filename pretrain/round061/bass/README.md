# What keeps a semitone descent clear?

[Design](PLAN.md) · [Observed contacts](inventory.json) · [Learning curves and calibration](results.json) · [Musician transfer](transfer.json) · [History and precision](precision.json) · [Hear the release change](../../../local/round061/continuonet-bass.wav)

Only the **admissible length of a held bass** enters R061. Out of 16,122 adjacent bass intervals in 175 aligned performances, 356 lasted at least 1.5 seconds and moved down by one semitone. These come from 40 written positions in five works played by seven musicians. A key continuing into the next interval counts as 100%. This bounds contact at the onset of the next bass and loses information about later release.

| Work | Intervals | Positions | Musicians | Median fraction held | Median remaining gap |
|---|---:|---:|---:|---:|---:|
| 001 | 36 | 4 | 4 | 100% | 0 ms |
| 002 | 138 | 11 | 7 | 100% | 0 ms |
| 003 | 2 | 1 | 2 | 99.7% | 5.6 ms |
| 004 | 28 | 5 | 4 | 99.0% | 17.5 ms |
| 005 | 152 | 19 | 7 | 99.5% | 9.6 ms |

The pooled 5th, 50th and 95th percentiles were 45.429%, 99.892% and 100%. Two works provide 290 of 356 observations. Both transfer works contribute to the descriptive range. The repertoire for that measurement is broader than the precise 763 approach. Neither the exact voicing nor the best release in context can be inferred from that range.

On a harpsichord the [build](../build.py) uses those endpoints only for a proposed bass extension in the [arrival study](../arrival/README.md). The proposed E♭3 occupies 86.49% of its interval. The original 31.98% did not support the three required upper notes together. Another 343 ms remain free before D3. Each mandatory contact, the original fingering, the adjacent motions and the absence of other left-hand work are checked again. A legal hand can still be musically too heavy.

## Does the player remember its own touch?

The labels are five categories of the fraction held. Compare the mean negative log probability of the correct class, and the mean of four Brier errors at .35, .60, .80 and .95. Lower is better. The first three works provide 9,034 training cases. The remaining works give 2,826 and 4,262 previously exposed test cases. Observations from real preceding intervals are available at inference. No generated release enters the fit. The score baseline also knows the local pace estimated from prior completed intervals. Recent adds the last articulation. Running adds a regularized average since the last break. Memory adds a recurrent state to the recent inputs.

| Signed-byte weights | 004 seed 6101 | 005 seed 6101 | 004 seed 6102 | 005 seed 6102 |
|---|---:|---:|---:|---:|
| Score | 1.063 | 1.114 | 1.045 | 1.106 |
| Recent | 1.062 | 1.100 | 1.046 | 1.089 |
| Running | 1.051 | 1.098 | 1.025 | 1.088 |
| Memory | 1.072 | 1.173 | 1.035 | 1.135 |
| Memory trained with weight and gradient rounding | 1.072 | 1.173 | 1.035 | 1.135 |

Running wins against memory on both measures in all four cells. When each musician is left out of training and tested on the two later works, running wins again in aggregate. Across seven individual musicians, two works and two measures, memory wins just 3 of 28 comparisons for seed 6101 and 4 for seed 6102. These repeated comparisons are correlated. None of the neural predictors was selected to control playback.

A change to one release eight events back changed the most likely class in 1 or 10 of 3,764 eligible queries, depending on seed. Sixteen back, 0 or 3 of 2,084 changed. Truncating to just one update worsened log loss. Beyond eight updates the effect varied by work. These are conditional forecasts under observed history. A recommendation for live playback still needs a test in which earlier choices are made by the player itself.

## Numerical checks

The 12-unit recurrence retains 75% of its previous state on each linked step. The maximum absolute discrepancy of 39 finite differences was below 2.5 × 10⁻¹¹. Full batches used 16-step truncated backpropagation and 60 Adam updates. A supplemental mixed-precision run rounded weights, inputs and scaled gradients through FP16 and retained full accumulators and optimizer state. It changed no most likely class on these two works. The separate quantization-aware run applied an eight-bit grid to the weights used during the forward pass and to gradients before the update.

For the 413-parameter recurrent predictor, full double weights occupy 3,304 bytes. Packed signed eight-bit and four-bit weight estimates including 32-bit column scales are 529 and 323 bytes. These estimates exclude the container and activations. Loaded arrays stayed at 3,304 bytes for every timing arm. Weight rounding alone changed 0 and 9 winning classes at eight bits, 4 and 99 at four bits. The decision that a key would cover at least 80% of the interval changed 29 and 3 times at eight bits. On the 180 qualifying held long descents, eight-bit rounding changed neither the class nor that binary decision. Median forward time on 7,088 observations was about 2.2–2.5 ms across all arms using floating kernels. No integer execution speedup is claimed. All fitted weights remain local.

Run from the repository root with the existing ACoRD files and alignments. [Project credits](../../../player/SOURCES.md) · [ACoRD license](../../../player/ACoRD-LICENSE.txt). Derived measurements use ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), CC BY-NC-SA 4.0.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p local/round061/bass
for stage in data train transfer precision
do
  .venv/bin/python -IB "pretrain/round061/bass/$stage.py"
done
```
