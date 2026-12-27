# Reading the bar and the approach to an ending

**Expose the written position in the checkpoint. Hold the learned coefficients.** The immediate approach and the arriving bass are promising for a narrower study. The combined predictor learned the training material and the development sonatas better than it transferred to other collections.

## Runtime

```python
from pretrain.round022.meter import meter22
rows = meter22.describe(p)
```

This is a stand-alone standard-library module. It reads written bass positions and the score-derived cadence plan. Neither model scores nor rendered notes affect the result. Two performances of the same planned score have the same descriptors.

Each row has a zero-based bass index `i`, `cycle`, exact `meter`, the bar and pulse lengths in quarters, a one-based `pulse` number, `fraction` through that pulse and the written `beat_q` offset. `accent` marks a downbeat. `strength` distinguishes downbeats, secondary beats in a four-pulse bar, other pulse starts, first subdivisions and finer divisions. These are conventional written groupings. They cannot settle a local hemiola, an implied pickup absent from the input or whether a player feels 6/4 in three.

| Signature | Pulses per bar | Quarter notes per pulse | Halfway through the bar |
|---|---:|---:|---|
| 3/4 | 3 | 1 | subdivision |
| 6/8 | 2 | 1.5 | pulse |
| 3/2 | 3 | 2 | subdivision |
| 12/8 | 4 | 1.5 | secondary |
| 4/4 | 4 | 1 | secondary |
| 2/2 | 2 | 2 | pulse |

Pass `time_signature` to retain a particular numerator and denominator. If only a quarter count remains, `signature_source="quarter_count"` marks the fallback. The duration of a bar alone cannot recover the written meter.

* `boundary_after` records whether the written bass is followed by another cycle, concludes the score, or continues normally.
* `phase` is preparation two bass events away, approach one event away, arrival at the goal, or continuing otherwise. `ending` specifies the projected goal within this window as `inside`, `turnaround` or `stop`. At a cadence across a repeat, the last bass before the repeat approaches the new cycle's first bass. Both belong to one turnaround.
* `kind` carries a classified cadence where the player has supplied one. A structural endpoint alone leaves it null. When landmarks compete, the closest takes priority. `goal`, `goal_part` and `to_goal_q` retain the figure-slot offset if the resolution comes later over one bass. The phase describes that bass event as a whole.
* A synthetic lead used by streaming playback can supply an apparent written ending. Apply these positions to the complete written scope, and use the actual transport state for deciding where playback ends.

[Checks](checks.json) cover nine signatures, intra-bass figure changes, malformed periods, cross-repeat resolutions, ordinary repeats without a cadence and five actual two-pass realizations in R021. Each of the five retained its verified MIDI digest before and after inspection.

## What we measured

The [fixed plan](PLAN.md) asks whether a new written upper-staff attack occurs strictly inside a bass note. It excludes both endpoints, tie continuations and grace signs. The same written upper note can be held during an entire bass interval without a new attack. The study measures activity, with no claim that it is ornamentation or a choice of fingering.

A usable lower onset must be the unique newly struck lowest key on the lower staff. Reject uncertain ties and overlapping lower replacements. Use exact rational note and measure offsets, follow tied keys within their layer, and separate discontinuities in the bar graph, repeats, alternate endings and meter changes. A goal can be a single editorial HC, IAC or PAC annotation at a fresh bass, or the final accepted lower event at an explicit endpoint. Approach and preparation require continuous bass events within a section. Annotated interior goals exploit editorial information from the score. They do not prove that a player can infer that analysis from figures alone.

A repeat followed by further bars can return or continue. A final repeat may return or exit the movement. No deterministic first-versus-last performance is imputed to these ambiguous written events. They have their own categories. The performance trace can distinguish actual numbered passes.

| Partition | Work groups | Movements | Bass windows | Preparation | Approach | Arrival |
|---|---:|---:|---:|---:|---:|---:|
| Train | 26 | 32 | 7,628 | 219 | 239 | 293 |
| Development | 23 | 23 | 6,705 | 224 | 236 | 263 |
| External test | 48 | 169 | 37,574 | 953 | 1,046 | 1,161 |

Use the existing S01 keyboard work grouping. Train on W. F. Bach and the early numbered Scarlatti selection. Choose regularization on separate Scarlatti sonatas. Test on the four separate collections below, grouping all Handel variations together. These are previously used research scores. Collections have equal weight, work groups have equal weight inside each collection and accepted events have equal weight within each group. Test observations are heavily dependent. Only 12 training windows lead to an unambiguous structural stop. Some test signatures, including 3/2, 6/4 and 9/8, were absent during training.

### Findings

Mean log loss in nats, lower is better. Duration includes local motion, neighboring bass durations, breaks and bar length in quarters. All other arms add features to this control. The grouped meter and ending arms include the downbeat flag. The displacement controls rotate the indicated block of the combined predictor within each movement.

| Model | Train | Dev | External | External Brier |
|---|---:|---:|---:|---:|
| Duration and motion | .43348 | .43277 | .42728 | .14615 |
| Add downbeat | .43031 | .43537 | .43383 | .14898 |
| Grouped meter | .40816 | .40085 | .43094 | .14331 |
| Ending position | .41517 | .40719 | .42822 | .14437 |
| Both | .39050 | .37012 | .43591 | .13920 |
| Both, displaced meter | .42271 | .35765 | .43640 | — |
| Both, displaced ending | .42701 | .42276 | .46384 | — |

| External collection | Duration | Downbeat | Grouped meter | Ending | Both |
|---|---:|---:|---:|---:|---:|
| J. S. Bach | .4061 | .4095 | .4148 | .3962 | .4095 |
| Couperin | .4308 | .4376 | .4304 | .4095 | .4061 |
| C. P. E. Bach | .5856 | .5906 | .6329 | .6158 | .6913 |
| Handel | .2867 | .2975 | .2457 | .2914 | .2368 |

Adding grouped meter to a downbeat improved two collections, short of three required. In the equal-length 3/4 and 6/8 subset it reduced loss slightly (.4808 to .4787), with the gain confined to 3/4. Rotating the meter block improved the combined model on development. The combined test Brier improvement coexists with worse log loss, consistent with a costly tail of confident errors.

Adding ending position to a downbeat improved three collections and passed that narrow comparison. Relative to the downbeat, the approach improved from .6865 to .6072 and the arrival from .4956 to .3864. The earlier preparation worsened from .5854 to .5971. On the structural-stop subset, the ending arm also worsened (.6038 to .7178). Overall it failed to beat duration and motion alone. Adding it to an already meter-aware model worsened aggregate external loss too.

The next defensible experiment would isolate the immediate approach and arrival, hold out more unequivocal stops and separate editorial cues from score-only recognition. A blanket increase of activity before an ending has no support here.

## Reproduction and credit

Run with Python 3.14 and NumPy 2.4.2. The feature packs stay in `local/round022/meter/`. All original archives remain unchanged.

```sh
.venv/bin/python -B pretrain/round022/meter/extract_meter.py train dev
.venv/bin/python -B pretrain/round022/meter/fit_meter.py fit
.venv/bin/python -B pretrain/round022/meter/extract_meter.py test
.venv/bin/python -B pretrain/round022/meter/fit_meter.py evaluate
.venv/bin/python -B pretrain/round022/meter/check_meter.py --data --trial local/pretrain/round-021/trial
```

`check_meter.py` alone checks pulse and boundary behavior and artifact identities. [Fit](fit.json) and [results](results.json) include source revisions, archive identities, model settings, work groups, exclusions and reversals. Data come from the DCMLab keyboard editions by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. See [original credits, editions and terms](../../specials/left/README.md#credits-and-terms) and [Handel HWV 430d](https://doi.org/10.5281/zenodo.14996996). Retain the edition and annotator credits, including Les Éditions Outremontaises, Pierre Gouin and Tom Schreyer. The new score-derived measurements and coefficients retain the [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) attribution, noncommercial and share-alike terms.
