# R045 capacity and design coverage

**Keep the 32-unit model.** With all 21 training designs, development loss selected the original width. Widths 128 and 320 slightly improved average held log loss, but each beat 32 on only three of six held designs and two of three seeds. Their average development losses rose faster after their selected checkpoints. The 320-unit model has 33,950 parameters, 9.92 times the original 3,422.

The strongest result is from using the whole existing bank. With width 32, held loss fell from .8164 to .7097 to .5299. All six held designs improved from the smallest to largest prefix. Design 31 got worse at the middle step. This comparison adds training examples and optimizer steps together and cannot separate those effects. It adds no new works, performances or independent musicians.

## Fixed comparison

[The plan](PLAN.md) uses the pinned six-array R045 corpus of synthetic finger assignments. Training prefixes follow the original SHA order. Five, eleven and twenty-one designs supplied 362, 817 and 1,736 windows. At 40 epochs those are 14,480, 32,680 and 69,440 window exposures, with 120, 280 and 560 Adam updates. The same seven development designs supplied 746 windows and six held designs supplied 421. These designs have already been evaluated in earlier rounds.

The script ran 30 fits with seeds 4501, 4502 and 4503. It retained the R045 optimizer, shuffle, architecture family and original scoring functions. The full width-32 run at 4501 reproduced all 40 training curves and the byte model exactly. Epoch and [capacity choices](selection.json) used development loss alone, saved before scoring the held rows. The loop spent 4.37 seconds fitting on one thread. No player was called.

## Mean performance across three seeds

Loss is cross entropy in nats. Gap is development minus training loss at the selected epoch. Drift measures the subsequent increase in development loss by epoch 40. Held variation is the population standard deviation across seeds. Accuracy is the exact first finger path. ECE uses the original ten confidence bins.

| Designs | Width | Train | Dev | Gap | Drift | Held ± SD | Accuracy | ECE | Byte loss |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 8 | 1.3901 | 1.4648 | .0747 | .0000 | 1.4697 ± .0593 | .6556 | .2383 | 1.4698 |
| 5 | 32 | .5286 | .8392 | .3106 | .0000 | .8164 ± .0051 | .7712 | .0938 | .8165 |
| 5 | **128** | .2614 | .7633 | .5019 | .0136 | .7363 ± .0094 | .7530 | .0425 | .7364 |
| 11 | 8 | .9131 | 1.0474 | .1343 | .0000 | 1.0299 ± .0141 | .7332 | .1399 | 1.0295 |
| 11 | 32 | .3526 | .7672 | .4146 | .0033 | .7097 ± .0059 | .7902 | .0471 | .7097 |
| 11 | **128** | .2782 | .7492 | .4710 | .0789 | .7061 ± .0061 | .7854 | .0539 | .7058 |
| 21 | 8 | .6820 | .7447 | .0627 | .0000 | .7610 ± .0169 | .7641 | .0907 | .7605 |
| 21 | **32** | .2970 | .5531 | .2561 | .0048 | .5299 ± .0042 | .8155 | .0363 | .5301 |
| 21 | 128 | .2842 | .5643 | .2801 | .0567 | .5242 ± .0098 | .8250 | .0475 | .5244 |
| 21 | 320 | .3106 | .5661 | .2556 | .1382 | .5276 ± .0173 | .8242 | .0371 | .5277 |

Width 128 won on development with both reduced prefixes. At five designs its held loss improved on all six groups and all seeds, although its exact choices were less accurate. At eleven it won groups 28, 29, 30 and 33, lost 31 and 32, and won only one seed. On all training designs width 128 won groups 29, 30 and 32 and lost 28, 31 and 33. Width 320 won 30, 31 and 32 and lost 28, 29 and 33. Width 8 lost all six groups at every prefix. Mean selected epochs for widths 32, 128 and 320 on all designs were 38.3, 20 and 12. The small held advantage of greater capacity needs fresh designs for confirmation.

[Summary](summary.json) records paired group and seed loss differences, parameter counts and both gaps. [Scores](scores.json) includes every run, group, novel-feature subset, float and byte result. The retained development checkpoints stay in the ignored local directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p local/round045/scale
.venv/bin/python -IB pretrain/round045/scale/study.py
.venv/bin/python -IB pretrain/round045/scale/summarize.py
```
