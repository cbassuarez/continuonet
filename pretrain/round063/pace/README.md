# Predicting the next interval

The model with extra history did poorly across the full comparison. The performance keeps the current three-interval response. Two statistics of the training partition inform the amount of variation in a moving hand.

## Evidence

[Plan](PLAN.md) · [Source decisions](../../round061/sound/sources.json) · [Count before decoding checks](inventory.json) · [Final exclusions](integrity.json) · [Fit protocol](LOCK.md) · [Results](results.json) · [Descriptions](description.json)

This is a new task on the existing V15 harpsichords. Omit 64 entries by work and one without usable music. Screening the remaining entries excluded 14 associated album items and 38 that gave a decoder error despite exit status zero. From the starting list of 689, 572 are eligible. Neither reference supplied in this conversation entered extraction, calibration, fitting or comparison.

Use two existing audio onset estimators. Keep successive attacks in agreement, split runs at failures and require at least six. A broad motion entails three changes in the same direction over at least eight semitones, two of them skips. The detector cannot identify the player’s hand or establish that all pitches belong to the same line. Sudden changes in timing can reflect other voices, coinciding attacks and measurement error.

| Partition | Recordings with windows | Runs | Windows with four preceding gaps | Broad runs |
|---|---:|---:|---:|---:|
| Fit | 262 | 3,794 | 9,898 | 200 |
| Other players on Magnatune | 194 | 2,642 | 6,236 | 113 |
| Other archive players | 99 | 2,239 | 6,099 | 86 |

[Learn](fit63.py) coefficients on recent log durations, using every combination of history clock and target clock. Constrain their sum to one to respect overall changes of speed. Compare broad training, adaptation to motion and training directly on motion. Balance movements within a recording, recordings within player and players within a partition. Include the incumbent, running means, shuffled controls, alternative history lengths, stability and signed-byte tests. Performer separation does not guarantee work separation.

The adapted four-interval forecast raised mean squared log error on broad movement by .01417 relative to R060 in the first held group. One of six players improved. It lowered error by .00680 against the best simple comparison in the second, with five of seven improving. Eight intervals helped on movement in both groups (.01554 and .00127), but hurt on the full comparison (.00365 and .00832). Both precisions failed the overall criteria. No R063 predictor replaces R060.

Among brisk broad runs the training median gap was 88 ms and the median within-run interquartile width was 31 ms on the broadband estimator. Harmonic estimates were 93 and 32 ms. Those first two statistics set the unbounded target scale. [How the player uses it](../sweep/README.md). The shape of the acceleration is a playing instruction. This study supplies no authority for pairing written notes inégales.
