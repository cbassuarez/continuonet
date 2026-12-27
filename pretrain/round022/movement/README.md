# Choosing how to move a hand between chords

**Use the two-join model in floating point as a candidate for complete decisions.** For movements that must go far, the current-grip model in int8 is a useful smaller conditional rival. Both remain subject to the surrounding player's constraints and listening review. Long memory and quantized backpropagation are research results.

The [plan](PLAN.md) fixes the question and controls. [Fit parameters](fit.json), [full results](results.json), [checks](checks.json) and the frozen inference tensors accompany this module. [The parent study](../PLAN.md) assesses changes to actual playing.

## What the labels say

At each bass attack plus 120 ms, read the depressed non-bass keys above it. ACoRD has no hand or finger annotations. It uses non-bass contacts as a proxy for upper-hand playing. On generated music use the actual right-hand assignments. The register is the midpoint of the two outside keys. Compare two such positions.

* **near** means less than five semitones of movement.
* **breath** means a more distant move with 45–250 ms of silence in the upper contacts before the first new attack between 75 ms early and 120 ms late.
* With a more distant move and no measured breath, **thin** means one or two upper keys, **full** at least three.

A single held key rules out a complete breath. A rolled chord can look sparse at 120 ms. A running voice can create an apparent shift. This is a measurement of postures, and genuine finger movement between those postures can be larger. Bass notes remain in time. Downbeats supply an audit stratum. A separate decision must establish that a musical phrase has ended. Never infer a phrase boundary from a large leap alone.

ACoRD works 1–3 trained the fit. Work 4 selected update and penalty. Work 5 tested the frozen fits. All are previously studied works played by the same seven musicians in five takes per work. The 12,523 supported transitions across 175 takes are dependent observations. Each player, then each work within player, then each take gets equal weight.

| Works | Taken / possible | Nearby | Light | Breath | Full |
|---|---:|---:|---:|---:|---:|
| 1–3 | 6,947 / 9,835 | 6,490 | 169 | 220 | 68 |
| 4 | 2,135 / 3,710 | 1,874 | 122 | 75 | 64 |
| 5 | 3,441 / 4,690 | 3,163 | 123 | 111 | 44 |

For the 35 takes with annotated bass links use those links. For the other 140 use the original aligner. Exclusions include missing anchors, incomplete or oversized grips, score breaks, intervals outside 240–4,000 ms and gaps longer than 250 ms. Per-source and exclusion counts are in the fit and test records.

## What transferred

The loss is mean negative log probability in nats, lower is better. The far-only column normalizes among thin, breath and full on joins where a distant move actually occurred. Selection used complete development loss. Far-only results inform a separate exploratory comparison when the surrounding score has already mandated travel.

| Decision model | Train | Development | Work 5 | Work 5 downbeats | Work 5 far only |
|---|---:|---:|---:|---:|---:|
| Constant | .29113 | .54215 | .38110 | .50365 | 1.02903 |
| Score, estimated clock | .27806 | .55721 | .37177 | .48954 | 1.00494 |
| Add current grip | .25539 | .48520 | .34034 | .46479 | .98212 |
| Add last two joins | .25548 | .47457 | .33331 | .46047 | .99113 |
| Add older recurrent state | .25238 | .48647 | .33374 | .46373 | .98417 |
| Recurrent with older stream exchanged between players | .25296 | .48802 | .33643 | .46987 | .98602 |
| Recurrent with older stream erased | .25810 | .47413 | .33510 | .46286 | .99203 |
| Recurrent with int8 backward rounding | .25439 | .47768 | .33218 | .46032 | .98471 |
| Permuted training labels | .29199 | .54341 | .39020 | .51307 | 1.07391 |

The current grip improved over score alone for all seven players on both evaluation works. Two joins of context improved on the current grip for five of seven players in each evaluation. Loss increased for 4054 and 8780 on development and for 1809 and 6974 on work 5. The recent model predicted 2.72% light moves against 3.61% observed on work 5. For breaths it estimated 4.20% against 3.52%. Estimated full moves were 1.90% against 1.32%. Its modal accuracy of 91.42% was slightly worse than 91.54% for always choosing near. Use probabilities with guarded alternatives. Raw accuracy would reward avoiding almost every leap.

Recurrent context feeds completed join i−3 into a 12-unit leaky state, with learned input map, retention per unit and output map. The preceding two joins remain directly available. Training propagates derivatives through the entire take without crossing a take boundary. Recurrent training loss improved. Development loss worsened, and only three players improved over recent on work 5, for both backward precisions. On the four-repeat ground, hiding solely transition 1 in older memory changed the largest probability by .01935 at event 4 and .00219 at event 10. All recent-model outputs stayed fixed. The clock and notes also stayed fixed. The diagnostic establishes computational reach, without a claim of audible improvement.

### Precision checks

The int8 backward trial rounds the loss error, each recurrent error passed backward through time and every parameter gradient to signed 8-bit blocks with dynamic scales, then restores them for floating-point matrix accumulation and Adam. A check on 16 steps verifies all 22 blocks and a nonzero gradient perturbation for each tensor. Full precision gradients passed central differences within 4.2e−12. No int8 speedup has been measured.

Post-training inference tensors use symmetric int8 per output column with floating-point scales and dequantized inference. Current-grip loss rose by .00091 on development and .00018 on work 5, below the fixed .001 threshold. Recent int8 exceeded the threshold on development (+.00145) despite a small increase (+.00011) on work 5. Use recent float. The gradient trial's lower work-5 loss does not override its development and performer reversals.

## Inference

```python
from pretrain.round022.movement import movement22 as movement

# p is an executed R021 performance. i is the zero-based target bass index.
probabilities = movement.predict(p, i, model="recent", quantized=False)
rows = movement.trace(p, model="recent", quantized=False)
if probabilities is not None:
    far = movement.predict(p, i, model="current", quantized=True)
    mass = sum(far[k] for k in ("thin", "breath", "full"))
    conditional = {k: far[k] / mass for k in ("thin", "breath", "full")}
```

Choose the model explicitly. The low-level default exposes the long-memory diagnostic. Only use the conditional variant when travel is already required. Competing gestures need the same executed prefix. The player must filter impossible movements first, preserve required preparations and confirm the final grip and release in actual events. An unsupported outcome is absent from the trace. A prediction may still be issued before later censoring is known. For missing observations leave that site to the original player.

The inference bundle contains only `movement22.py` plus the selected NPZ files under `weights/`. The implementation uses NumPy. Complete replay agrees with batch inference within 2.3e−16. The fresh native short case and repeated ground pass 68 prefix checks across four models. Clipping future releases, hiding subsequent attacks and withholding the arrival's tempo give exactly the same probabilities. The models only observe these performances. The [integration study](../PLAN.md) owns executable alternatives.

## Reproduction

From the repository root, with Python 3.14 and NumPy 2.4.2. The commands regenerate artifacts in this directory. The source ZIP can be selected with `--archive` in each extraction.

```sh
.venv/bin/python -B pretrain/round022/movement/extract22.py train dev
.venv/bin/python -B pretrain/round022/movement/fit22.py fit
.venv/bin/python -B pretrain/round022/movement/extract22.py test
.venv/bin/python -B pretrain/round022/movement/fit22.py evaluate
.venv/bin/python -B pretrain/round022/movement/check22.py --data --trial local/pretrain/round-021/trial
```

Without the study archives, `check22.py` alone verifies frozen identities, quantized tensors and boundary rules. The fit uses seed 22031, two L2 strengths, full-batch Adam for 120 steps, and development selection every five updates. Complete learning curves and private feature packs are in `local/round022/movement/`. No original performer MIDI is distributed here.

### Credit

Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), [ACoRD – Aligned Continuo Realization Dataset](https://hdl.handle.net/11234/1-5963). See [source and archive identity](../../../player/SOURCES.md). The new adaptations include upper-contact extraction, gesture classification, sequence training and quantization. The ACoRD-derived tensors and results retain [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt).
