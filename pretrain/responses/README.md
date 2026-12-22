# R012 · When another finger moves

The local bar can carry a part across several figures. At one bass, a second present part may keep its pitch or release, change together with a guide, or change independently. This study asks which of the three decisions is likely. It does not learn the performance speed of an ornament or the key's release time. The [pretrained parameters](../../player/models/answer27.json) run with the supplied player. The reference remains unchanged.

~~~python
import reader, assess10
from pathlib import Path

take = reader.answers(
    "F2*3 | A2:6*1.5 Bb2*1.5 | C3:54-53*3",
    key="F", meter=3, passes=8, finish="F2:53*3",
    bpm=92, seed=121224, title="A three-bar ciaccona in F",
    rh_options={"school":"couperin"})
Path("example.mid").write_bytes(assess10.encode(take))
pair = take["voicelines"][6]["answer27"]["offers"][0]
print(pair["x"], pair["p"])
~~~

Run in `player`. Use `python -B check_answers.py` for the full performance test. When the previous two quarters of right-hand contact are hidden at slot 6, the moving answer from C4 to D4 disappears. The same guide, current ties and preceding MIDI are verified on both performances. The first different attack is at tick 11801. A key lifted earlier can be the first audible consequence.

### The pretraining task

The [feature function](../../player/answer27.py) receives only the current bass, proposed guide, supporting key, current ties and two quarters of past upper contacts with durations censored at the decision. No future movement of the support appears among the features. The [optimizer](fit12.py) fits multinomial logistic regression. Ordered pairs at the same bass share the observation weight. Each work has a cap. Vocal and keyboard sources receive distinct budgets. The [credits](../../player/ANSWER-CREDITS.json) identify 899 files across all splits. Keep the [source notices and terms](../../player/SOURCES.md).

The 38,725 fitting examples are written voice pairs over 20,658 bass spans, across 624 files in 363 groups. JRP contributes 31,700 pairs and 610 of 3,700 nominal weight units. Of the keyboard material, 1,429 pairs come from Frescobaldi's Fiori musicali, 491 from explicit upper voices in MusicXML and 694 from the supplementary Scarlatti sample. Other parts give evidence about movement together and apart. These counts do not measure harpsichord performances.

Development on 6,014 questions selected the 82-feature model. On 4,486 held questions from 56 groups, mean keyboard log loss was 0.569, versus 0.670 for the clock. The improvement persisted when each of five sources was removed. The selected model still predicts too many simultaneous changes (20.2% versus 17.0%). It is an observational prior.

### The playing experiment

[The joint decision](../../player/joint27.py) reweights existing legal options inside the player, then the usual physical checks can reject them. `response27='trace'` records the probabilities without intervention. `'clock'` uses only time and activity. `'fixed'` applies a constant preference for concurrent changes. `'no_past'` removes earlier contacts while retaining current ties. `mask27=[6]` isolates one cut. Use these as entries in `rh_options`. The experiment applies to measured repeats. A single pass uses the ordinary chain mechanism. The earlier [bar predictor](../bars/README.md) sets up the guide. The extra bound-approach screen and mobile-rank recovery are enabled uniformly for all arms.

All 496 matched attempts completed. Against the trace control the active player changed 37 of 62 performances. Removing the past changed 40, including 32 with a verified common prefix, same local inputs and an altered emitted answer. Against the original reference, short notes below 60 ms followed by over 100 ms of air in the inferred part fell from 52 to 2. The same respective counts were 3 and 2 versus trace. The majority of that improvement came from the earlier bar change.

**Held.** The active player kept 520 of the reference total of 588 scalar runs. This missed the 90% threshold. The unchanged trace had 538. The new inputs changed real decisions, but wider coherence and musical acceptance remain open. See [checks](../../player/ANSWER-CHECKS.json).

### Offline fit

The permissioned feature inputs are separate from the repository. [Exact input hashes](inputs.json) identify the three partitions and extra Scarlatti training file. Each directed observation stores a work and file, family, span identifier, reciprocal-weight denominator, predictor dictionary and observed class. No scores are needed to play.

~~~sh
export CONTINUO_RESPONSE_DATA=/path/to/response-features
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -EB fit12.py train
python -EB fit12.py test
~~~

Run from this directory with Python 3.14 and NumPy 2.4.2. Use `CONTINUO_RESPONSE_RESULTS` for a separate output folder. The default is `results/`. The manifests check exact bytes including compression in the original environment.
