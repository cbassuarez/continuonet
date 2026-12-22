# R011 · Written attack patterns across a ground

When a keyboard player continues an idea, does the preceding bar tell us enough, or do earlier statements of the ground matter as well? This study predicts the attacks within a bar after observing earlier notes. Pitches are chosen by the player.

The published files include [942 training contours and the local bar fit](../../player/models/bar26.json), [credits](../../player/BAR-CREDITS.json), [split assignments](../../player/BAR-SPLITS.json), [the optimizer](fit11.py), [features](../../player/bar26.py), [the playing code](../../player/passage26.py) and [results](../../player/BAR-CHECKS.json). Training uses 9,297 beat targets across 2,682 source bars. Only 738 return bars are available for the earlier-statement question.

A beat has four binary attack slots and a seventeenth class for other subdivisions. Train a conditional softmax over beat types with the previous observations, metrical position and the already predicted part of the bar. Compare with constant, metrical, last-bar, literal-copy and shuffled controls. Split by source and preserve whole works. The new component is evaluated separately. The inherited player has seen some keyboard sources before. Complete performed bars are reconstructed after passage selection and finger checks. The corrected features treat saved JSON lists and runtime tuples consistently.

On 212 transfer bars across three works the local model's mean loss of 1.616 per beat fell to 1.572 with earlier statements. The gain reversed on Finger. It also reversed in aggregate after leaving Bach out of the training data. The older-statement coefficients remain excluded. Constraining the whole hand to one moving part lost too much scalar and inner movement on actual playback.

To try both forms from the `player` directory, pass the same repeated text and settings to `reader.chains` with `rh_options={'mobile24': True, 'bar26':'local'}` and then `rh_options={'mobile24': True, 'bar26':'open'}`. The second permits both parts to move. See the [response study](../responses/README.md).

## Fit from prepared data

The inference tests need no source archive. The optimizer expects the three permissioned feature files identified by the [manifest](inputs.json), outside the repository. The score-specific alignments and input files are not bundled. A row contains the source identifier, composer, role, group, statement number, local measure, number of measures, current and preceding beat shapes, earlier statements, and a flag excluding copied pairs from the loss.

~~~sh
export CONTINUO_BAR_DATA=/path/to/bar-features
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -EB fit11.py train
python -EB fit11.py test
~~~

Run here with Python 3.14 and NumPy 2.4.2. `CONTINUO_BAR_RESULTS` sets the output folder. The default is `results/`. Byte hashes are specific to the original numeric and compression environments. See [adaptations and terms](../../player/SOURCES.md).
