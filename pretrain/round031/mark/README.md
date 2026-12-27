# Forecasting a written bass ornament from previous marks

**Keep automatic lower turns off.** Earlier notation is informative about the density of marks in this movement. A simple meter, duration and register model with the same density adaptation beat the candidate on average. It also performed better on sites resembling an available turn. Scrambling mark order within the evaluation file actually improved average loss for the full set. There is little evidence for learning a particular sequence of ornaments from this experiment.

[Plan](../PLAN.md) · [Fit](learn.py) · [Saved estimates](weights.json) · [Inference](history31.py) · [Results and omissions](results.json) · [By work](works.json)

## Trial

Reopen the [R027 keyboard evidence](../../round027/bass/README.md) without new source acquisition. Retain its complete file order and its work split. Fit on 55,183 hosts across 119 groups with just 115 marked attacks. Put 4,894 development attacks aside. Test on 42,926 lower notes in 93 groups across eight previously examined collections, including entirely unmarked files. These groups contain 268 marked attacks and only 74 single mordents. The placement subset requires both immediate neighbors known, MIDI 48 or higher, half to one and a half quarters, and no adjacent repeat or semitone. Its 8,374 test hosts include 52 marks and 19 single mordents. This screen has no physical authorization power. This score task uses the R027 bass partitions. The [separate cadence inventory](../evidence/README.md) excludes nine training groups with earlier reserved cadence roles. No cadence labels enter fitting.

Fit the probability of any written bass sign or grace at a clean host by regularized logistic regression. Sum log hazards for all earlier clean hosts in the same file, resetting at each file. Unmarked files contribute throughout. A unit-mean gamma multiplier on the hazard allows files to differ in density. Estimate its prior shape on training files only. Use the number of earlier marks as a count with exposure equal to the earlier summed hazards. This approximate count update treats each marked host as a single observation. It is conditional on previous *written* signs, unavailable for an improvised reading of unmarked bass. A generated ornament feeding its own estimate could start a feedback loop.

Each held forecast is made before the current mark is observed. The suffix-change control flips the current and later labels halfway through each file. All 51,805 checked probabilities through the flip point held exactly. Forward evaluation from the saved full and integer slopes agreed with the vector calculation within 4 × 10⁻¹⁶. The within-file order permutation uses later labels for diagnosis only. It cannot be used as a causal forecast.

## Loss per host

Average over hosts in a work, works in a collection, then collections. Lower is better. Mark rate and mean forecast share these weights.

| Predictor | Test log loss | Brier score | Mean forecast | Placement subset loss |
|---|---:|---:|---:|---:|
| Earlier lower head | .06969 | .01303 | .00359 | .07847 |
| Refit bass | .07063 | .01306 | .00309 | .07800 |
| Adapting constant | .06040 | .01250 | .01090 | .05177 |
| Adapting clock and register | **.05083** | **.01170** | .01020 | **.04920** |
| Adapting bass and clock | .05695 | .01309 | .00923 | .05773 |
| Train labels shuffled by file | .05730 | .01244 | .01009 | .05407 |
| Evaluation history permuted | .05613 | .01270 | .00674 | .06529 |
| Adapting bass, 8-bit slopes | .05693 | .01308 | .00923 | .05769 |

Mean observed mark rate was .01334. The adapting bass improved log loss over fixed bass and the earlier lower head on all eight collections, but its Brier score was slightly worse than both. Against the adapting clock it won six, losing on Buxtehude and Couperin. Omitting Couperin changes that comparison from .05695 versus .05083 to .02868 versus .03008. Couperin is one held work group. The candidate's declared test fails. The adapting clock is an exploratory result.

For signed eight-bit reconstruction the intercept and gamma shape remain floating point. Round the non-bias slopes using the maximum absolute value divided by 127. Relative to full precision, nine of 42,926 held forecasts crossed .01 and the largest absolute probability change was .00497. This is a numerical probe. The threshold has no effect on the reader. No runtime compression claim follows from storing integers in JSON.

## Reproduce

Use the authorized local [extraction](../../round027/bass/collect27.py) and its credited DCMLab and PDMX sources. Retain the original [source ledger](../../round026/banks/inventory.json), [lower-staff credits](../../specials/left/sources.json) and local research terms including CC BY-NC-SA 4.0 on the applicable material. Only coefficients and aggregate statistics are stored here.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -IB pretrain/round031/mark/learn.py
~~~
