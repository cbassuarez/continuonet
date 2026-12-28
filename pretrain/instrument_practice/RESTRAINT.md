# Is every kind of activity rarer in a siciliana?

Quantz's advice about a dotted 12/8 siciliana treats shakes, appoggiaturas and slurred semiquavers differently. See the discussion in [Helen Crown, p. 173](https://orca.cardiff.ac.uk/id/eprint/50783/1/THESIS.pdf#page=191). A multiplier of one quarter for every division in the local viol study is an audible editorial experiment. Neither the number nor its transfer across instruments is in that source.

## Question before scoring

Count the fresh upper chords and printed signs in the two prepared Couperin movements labelled *Siciliene*. Include unmarked chords. Compare all marks, short trills alone, and the remaining marks separately. Inspect spans of at least 1.5 quarters, the current minimum written value for a viol division. Tabulate meter and exact lengths to distinguish lack of long notes from lack of signs. Look separately at the prepared *Badinage* as a named movement in a held collection. Its title alone cannot identify the dance the user called “badaniere”.

Use the same known signs, written pulse and filters as the [pretraining study](fit_time.py). Omit both entire collections containing the two siciliennes as well as the existing five reserve collections from all fits. Use a fixed written-length model with equal training mass per remaining collection. Test it against a quarter of the predicted probability on every chord of each target, including short notes. Also compare only exact matches of meter, written value and downbeat, pulse or other start, with equal title weight in each training cell, requiring three training titles from at least two collections. Do not impute unsupported cells. Repeat the raw counts excluding any chord with a tie into or out of it.

Two titles cannot settle a national style, separate the composer's habits from an editor's or estimate played ornament rates. A blanket quarter-rate prior gains no support unless it improves predictive loss on both siciliennes for every target with positive examples. Preserve failures, any missing support, and the existing playback for matched comparisons. No new training on the five previously studied reserve groups.

## Findings

The [fit](restraint.py) uses 11,748 upper chords in 62 other titles. [Full counts and estimates](restraint.json) retain each written length separately. The long column includes **all** sign types. The two rightmost columns are negative log probability for any mark on all durations. Lower is better.

| Movement | Chords with a mark | Short trills | Other signs | Marked long chords | Full estimate | Quarter estimate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Concert 6, Siciliene | 36/230 | 36 | 0 | 4/5 | .4133 | .5011 |
| Concert 7, Siciliene | 25/154 | 21 | 4 | 5/12 | .3768 | .4444 |
| Concert 12, Badinage | 82/378 | 51 | 31 | 16/23 | .3980 | .6296 |

In these two 12/8 movements, nine of 17 long chords have a printed sign, against 52 of 367 shorter chords. Removing tied chords left 36 of 229 and 24 of 146 marked overall. A quarter of the estimated probability performed worse for short trills in both movements. It performed better specifically for the remaining marks. There are only four of those. The minimum matching requirement left **zero** exact comparison chords for the two 12/8 movements. This sample cannot distinguish a metrical effect from a style effect. The mixed 6/8 and 4/4 *Badinage* had 82 marked among 349 supported matches against an expectation of 63.84. This is one descriptive case.

The blanket reduction failed this check for written signs. Keep printed signs, a player's extra graces and a bass player's own divisions separate. The preview retains the experimental restraint on optional bowed gestures for comparison. Treat it as unvalidated. No exception is inferred from *Badinage*. Reproduce from the checkout with `.venv/bin/python -IB pretrain/instrument_practice/restraint.py`. The same MR05 sources, exclusions and [attribution](README.md#research-credits) apply.
