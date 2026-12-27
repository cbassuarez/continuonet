# R124 · Rhythm on an exposed harmony

[Question](PLAN.md) · [Empty panel and amended screen](SUPPORT.md) · [Fit and selection](choice.json) · [Transfer and calibration](transfer.json)

Use the existing R108 byte network to compare *timing within an active pulse*. Keep the decision to enter and the number of fingers outside this fit. The fine-tunings did improve some long-note losses. They all failed at least one check for retention across the rest of the music.

Training revisited 27,539 pulses from the R098 editions and R101 licensed performances. There were 2,743 sustained or repeated, otherwise unchanged pulses and 2,249 with an upper entry. These are opportunities from previously counted works. The performance split counts work and player pairs for weighting. Each held work has seven players and five takes per player, often at the same written positions.

There were no eligible cases on performance 004. Two fresh networks learned the full R108 task with work 002 or 003 excluded from all stages of that fold. Each was then adapted without the excluded work. The original R108 hyperparameters had been selected using these works as training material. The folded tests are developmental. The two later transfer panels were outside the new selection but had been used for other questions.

The 24 adaptations used restricted or full gradient updates, including an eight-bit approximation of the gradient between successive time steps. Backpropagation used a window of 24 pulses. A four-step readout update with 55% emphasis on the subset took composite loss from .763 to .750 nats. It also worsened ordinary pulse prediction by .030 on the 002 comparison, over the preset .008 tolerance. **No replacement weights.**

| Active rhythm, group mean loss in nats | Active pulses | Marginal | Byte model | Reset state | Shuffled preceding pulses |
|---|---:|---:|---:|---:|---:|
| Development scores | 322 | 1.977 | .886 | 1.211 | 1.238 |
| Left-out performances 002 and 003 | 1,174 | 1.936 | 1.777 | 1.728 | 1.749 |
| Separate earlier editions | 249 | 2.063 | 1.727 | 1.754 | 1.532 |
| Performance 005 | 646 | 2.049 | 1.650 | 1.776 | 1.630 |

Lower is better. The timing head passed the comparison with the pooled frequencies in each family. Shuffling beat the real order in three comparisons. This does not establish a benefit from the particular preceding sequence. Changing performance grouping from 60 ms to 35 and 90 gave 1.670 and 1.627 on 005. Confidence calibration error was .095 at 60 ms. On the two later panels the byte model disagreed with float on 1 of 304 and 4 of 719 preferred rhythm classes over all eligible pulses.

The entry test lost to the marginal on 005. The group test failed on the earlier editions and across the performance development folds. It estimates a conditional probability by dividing two predicted masses. One raw grouped probability on 005 exceeded the estimated active probability, so bounding is needed. Neither head is used here.

The original byte payload remains 12,547 bytes encoded and the decoded arrays occupy 33,280 bytes. Native elapsed time was about 12 microseconds per step for both decoded and original float matrices in this run. No claim of integer arithmetic. Run `fit124.py` and `transfer124.py` with the same single-threaded repository Python and local sources as [R108](../round108/README.md).
