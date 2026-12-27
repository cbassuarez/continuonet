# R108 · One memory for performed and printed pulses

[Training question and thresholds](PLAN.md) · [Fits](fits.json) · [Selection and controls](choice.json) · [Precision](precision.json) · [Transfer](transfer.json)

A 32-unit gated model now forecasts eleven attack groupings and five additional hand observations from a common musical prefix. The 71 inputs use bass, meter, position and three prior observations. There is no source identifier or listener material. The 60 printed work groups and three performed works contribute 19,548 and 7,991 pulses respectively. ACoRD receives 35% of training weight, balanced across work and player. The work and person identifiers are discarded before inference.

On the three development panels, the 8,320-parameter model scored 1.687 nats on average at epoch 56. A second seed scored 1.683. The affine model reached 1.808, the 12-unit model at epoch 56 scored 1.711, and the 64- and 96-unit alternatives scored 1.695 and 1.691 at that epoch. Larger networks reduced training loss. The smaller 32-unit fit retained the advantage on the combined development criterion. The 24-pulse truncated gradient allowed the actual state to continue across training blocks. The 8- and 48-pulse controls scored 1.696 and 1.687.

| Material | Joint byte | Reset | R098 printed | R101 performed |
|---|---:|---:|---:|---:|
| Earlier editions | 1.340 | 1.531 | 1.390 | 2.566 |
| Reserved 2/4 performance | 1.842 | 1.957 | 2.805 | 1.782 |
| Prior player, 60 ms grouping | 2.089 | 2.055 | 2.412 | 2.306 |

Lower macro log loss is better. The last row measures fidelity to an earlier generated distribution. Resetting the state actually improved that match. Permuting history improved the fit to the development performance in both seeds, even though erasing the recurrent state or displacing the bar worsened it. The reserved performance and separate editions lost accuracy under the permutation. These controls limit claims about the general value of any particular previous beat. No named dance, ideal tempo or ideal ornament rate is inferred here.

The [selected payload](pulse108.json) stores signed eight-bit matrices and floating scales and biases, 9,200 bytes before transport encoding. It expands to 33,280 bytes of float32 arrays. Post-training rounding changed 23 of 7,227 top classes. Quantizing the weight and state gradients as well as the forward weights changed 37. Four-bit storage changed 409. Even restricting four bits to the recurrent matrix changed 119. Across the two reserved panels, the selected byte format changed five and 19 choices. The actual player still needs its own decision and cadence comparison.

Run `train108.py`, `precision108.py` and `transfer108.py` with single-thread repository Python and `-IB` after [R098](../round098/README.md), [R099](../round099/README.md), [R100](../round100/README.md) and [R101](../round101/README.md). The trials and hash-checked temporary weights are local. Reuse an existing fit only with the matching source files.
