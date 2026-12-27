# Which upper voice can move over A♭?

**R022 research candidate.** A controlled change reaches both versions of the requested A♭–G ending. At seed 71102 the native player divides the C. The fitted variant divides the F, leaving C clear before B♮ or B♭. The same G key remains depressed across both bass notes. Prefix, written bass, left hand, structural grips, clock and instrument match. This is one musical comparison in two qualities. It has no listener preference yet.

## What learned

A [fixed plan](PLAN.md) asks a narrower question than how much to ornament a half cadence. Given two projected grips and a written bass step, does a named upper voice reach its endpoint directly, include an interior attack without changing direction, or change direction? There is no blanket increase in activity at a fifth. Actual keyboard ornaments are one possible realization of the written shapes. The source target includes anticipations and rearticulations. It cannot infer a historical rate of spontaneous ornamentation.

The [data and credits](../../specials/CADENCE-SOURCES.md) cover JRP, *Il Lauro Secco*, Monteverdi, Frescobaldi, Schütz and Corelli. [Work groups](../../specials/work-splits.json) follow S01. This is a reused research split. Discontinuous or under-bass parts and unmeasured windows are excluded. Of the 39,733 semitone opportunities, 1,376 failed continuity or register checks and 57 lacked beat or meter. The 42 inputs use written duration and pulse, bass motion, distance, register and both harmonic endpoints. No interior pitch or attack appears in the features. The network assumes planned grips, so knowing the second pitch is a legitimate advantage over prediction from an unharmonized bass. The approach can fail if an emitted voice departs from that plan.

A single 20-unit tanh layer predicts three probabilities. Backpropagation trains 923 parameters on 94,470 non-semitone voice pairs across 247 training groups. Adaptation uses 26,805 semitone pairs from the same 247 groups. Batch size 384, fixed seed 22076. Training examples are weighted inversely to the square root of their group size. Development selection and evaluation average equally across works. All 12 central gradient checks passed, with maximum absolute error below 1e−10.

| Written descending semitones | Groups | Parts | Clock | Frozen | Semitones only | Adapted |
|---|---:|---:|---:|---:|---:|---:|
| Held work groups | 63 | 2,695 | .584 | .401 | .347 | .326 |
| Of these, incoming major sixth rising a whole tone | 38 | 132 | .408 | .431 | .372 | .382 |
| Of these, incoming major third falling a step | 48 | 483 | .488 | .468 | .444 | .437 |
| CRIM transfer | 39 | 5,677 | .633 | .419 | .408 | .381 |
| Peri transfer | 1 | 52 | 1.536 | 1.099 | 1.205 | 1.139 |
| Dowland transfer | 1 | 221 | .745 | .513 | .497 | .492 |

These are log losses in nats. Lower is better. Constant and shuffled controls scored .752 and .753 overall on the 63 groups. Adaptation beat the clock in 60 groups. The exceptions were Dufay's *Ave maris stella* verse 2, Mar3021 and Rue2021. The 95% interval from work resampling for the difference against clock was [−.302, −.210]. JRP accounts for 52 of 63 test groups. On the exposed rising sixth, training on semitones alone edged out adaptation. On that same narrow subset the clock beat adaptation in Peri and Dowland. No exclusively Phrygian or performer-specific claim follows. See [metrics](checks.json) and [work reversals](work-loss.json).

## Using the native worker

Copy the four [checked files](package.json) into the isolated trial's `r022/cadence/` directory. In `mr06/perform.py`, where the isolated worker would invoke `respond(job)`, use

```python
from r022.cadence.worker import handle
performance = handle(job, respond, mode='learned')
```

The caller must use the complete guarded mixed harpsichord trial with MR09 and free placement. Coordinate a single matched-clock study at a time. `first` keeps native output. `rules` suppresses a proposed entry when there is an available gesture, leaving other native activity in place. `clock` uses only durations and meter. `learned` uses the fitted model. The standalone `policy.inspect(p)` describes contacts. `policy.select(candidates)` is an optional whole-take ranker, which does not guarantee a matched prefix. The worker uses a same-seed proposal instead.

A written minor-mode terminal fifth qualifies on a real descending semitone from a major sixth or simultaneous seventh and sixth. Pass `landings={3:'v'}` to mark an interior root position at the fourth expanded bass event. The chosen third must already agree with the harmony. Use `'pass'` to suppress an opportunity. A held seventh and the direct rising sixth are protected independently from the model. The model can adjust entry by at most one logit and rank by at most 1.2. MR09 and the native hand validators remain active. The proposed clock is fixed to the reference before realization. After generation the reference returns unchanged on a failed contact test, changed bass, clock, prefix, registration or structural grip. Inspect `p['r022_cadence']['errors']` for a declined proposal. A native reference may itself lack the requested special connection. This study protects the change and does not repair all native grips.

[33 playback cases](playback.json) across four arms produced 132 native-validated takes. There were 14 ornament entry opportunities, 11 structural declines and two learned changes from both clock and native. These counts overlap. The two accepted changes use the same seed with different thirds. Among 12 seeds per third no other change survived. The rhythm of the short 3.12 study and its direct whole step remain intact. Ordinary tonic, ascending semitone, unmarked interior and explicit pass controls stayed unchanged. In the [isolated package](package.json), both qualities, the short 3.12, repeated ground and tonic control reproduced their exact MIDI digests. This small yield is a reason to hold the change for review. The existing separate left-hand review remains pending.

## Reproduction

From the model checkout with its local archives, private trial and NumPy environment

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round022/cadence
.venv/bin/python -B "$D/fit.py"
.venv/bin/python -B "$D/check.py" --player
.venv/bin/python -B "$D/package_check.py"
```

Without the private data, `check.py` alone checks the saved fit, work summaries, conflicting requests and trigger controls. The demonstration configuration is one pass through `C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2` or `G2:853*2` at the end, C minor, 4/4, even timing, 76 bpm, seed 71102. The test writes local artifacts named `major-71102` and `minor-71102` to avoid case-insensitive filename collisions.
