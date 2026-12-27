# R112 · How long can the right hand stay in motion?

[Musical question](PLAN.md) · [Decision rules](FIT.md) · [Extraction](extract112.py) · [Fit](fit112.json) · [Later check](check112.json) · [Export](export.json)

I separated two questions. Can we tell when the upper staff is likely to articulate several times over one bass? Once it is busy, can we tell if it will keep running by step? Recent activity traveled much better than the shape of a run.

These are new observations of the already counted [R098 editions](../round098/editions.json). They contribute **zero** additional independent works. A row begins at a newly struck floor note and ends at the next such note or the end of continuous written support. A simultaneous chord counts once. A tied note contributes to occupancy without another strike. No unfolded repetitions, listening recordings or inferred fingers. [Source credits](../round074/credits.json)

| Split | Editions | Work groups | Bass spans | ≥3 upper groups | Step path | Same voice path |
|---|---:|---:|---:|---:|---:|---:|
| Fit | 68 | 60 | 36,435 | 3,245 | 1,419 | 1,383 |
| Held works | 20 | 20 | 11,386 | 1,112 | 470 | 453 |
| Held composers | 10 | 10 | 1,544 | 266 | 85 | 81 |
| Later check | 9 | 8 | 1,563 | 258 | 149 | 146 |

## Evidence for the player

Work-balanced negative log likelihood in nats. Lower is better. The first two columns predict at least three new upper onset groups. The other two predict a step path, including silent examples as negatives. The strict subset overlaps the later check.

| Split | Bass alone | + activity | Step from activity | + previous shapes |
|---|---:|---:|---:|---:|
| Fit | .2073 | .1353 | .1169 | .1038 |
| Held works | .1852 | .1241 | .0972 | .0849 |
| Held composers | .2667 | .2335 | .1598 | .1561 |
| Later check | .3925 | .2596 | .2594 | .2084 |
| Strict later | .3396 | .1911 | .1126 | .1193 |

* Activity improved six of eight later work groups. It lost on Chambonnières and Purcell. Later Brier error fell from .1277 to .0796 and ten-bin calibration error from .1337 to .0510. The pulse-or-longer subset still has .5239 loss and .0872 calibration error. A printed-work probability cannot set the ornament frequency of a continuo player directly.
* The longer shape predictor cleared the numerical admission screen for unconditional step paths. Its gain over density was .0510 nat overall, with **.4534 in one of eight groups** (Seixas Sonata 24). It lost on five, including the two where activity also lost. Excluding Seixas reverses the average. The conditional task restricted to already busy spans failed the calibration screen. I am withholding both step models.
* The [57 coefficients](activity112.py) take 25 inputs about meter, length and bass motion and eight about each of the last four spans. The preceding shapes and pitches cannot enter this prediction. [Export verification](export112.py) compares all 50,928 scores with the matrix computation within 4 × 10⁻¹⁶. This is a forecast of written activity. A player trial must still decide the form, family and voice, use its own issued attacks and verify the result.

## Replay

Use repository Python with `-IB`. Run `extract112.py fit work composer`, `fit112.py`, `extract112.py check`, `check112.py` and `export112.py` in that order. The local inputs and edition ledger are the R098 ones. The digest-bound feature rows stay under `local/round112/`. Reserve the later works for replication of this comparison, as further tuning on them would consume the holdout.
