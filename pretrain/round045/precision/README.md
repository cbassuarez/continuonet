# Precision in the R045 masked hand learner

**Keep the installed weights.** Quantizing each parameter gradient to signed bytes with residual feedback preserved every held first choice, and the eight exposed performances retained their exact fingers. Training both weights and gradients at eight bits placed one extra teacher path first but raised log loss on **all six** held bass designs. Neither outcome warrants a model change.

## Reproduction and controls

[The plan](PLAN.md) used the original six array digests, 384 synthetic draft performances, 2,903 three-strike windows and 34 independent bass shapes. The fit, development and held sets contain 1,736, 746 and 421 windows across 21, 7 and 6 shapes. These are assignments from another solver. They cannot establish a historical preference, an expert judgment or how much ornamentation to use. Sixteen held feature vectors were seen during training. All metrics are also available on the remaining 405.

All arms use the same seed 4501, 75 inputs, 32 tanh units, 30 classes, 40 epochs, 560 updates in identical order, Adam .003 and a checkpoint chosen by lowest development loss. Central differences at initialization used 17 training rows, float64 arithmetic and a step of 0.00001. Across all 3,422 parameters, the maximum absolute error was 6.49e−11 and the relative L2 error 4.79e−10. The reference reproduced every train and development curve point, the selected epoch, held numbers and the exact 9,343 bytes installed in the R045 player. The original shuffled-label rival got 111 of 421.

The FP16 arm rounds the operands of forward and backward matrix products and accumulates in float32. W8 rounds hidden and output weights per output column on every batch, using a straight-through update of the float32 master. G8 adds the last residual to each of the four real parameter gradients, divides by its own absolute maximum over 127, rounds to signed bytes, dequantizes before Adam and carries the new error to the next batch. The plain arm drops feedback. The four-bit trial uses seven positive levels and seven negative levels plus zero in both paths. The same simulator stores those levels as bytes. Biases, nonlinearities, Adam, residuals and master weights use float32. Feedback is confined to parameter gradients. These runs do not exercise integer matrix hardware.

## Results

The table measures the exported weights with the installed single-row scorer. All arms use the R045 byte format, with four-bit levels for the stress test. Changes compare the argmax with the installed predictions. Loss is in nats and calibration is ten-bin expected calibration error. Time covers the training loop with epoch evaluation. Peak memory covers the complete isolated Python process.

| Training | Epoch | Hits / 421 | Loss | Calibration | Changed | Hits / 405 novel | Seconds | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FP32 → installed | 39 | 348 | .52969 | .03798 | 0 | 334 | .194 | 59.91 |
| FP16 operands | 39 | 348 | .52962 | .03795 | 0 | 334 | .269 | 58.89 |
| W8 | 36 | 349 | .53555 | .05043 | 4 | 335 | .183 | 59.00 |
| G8 | 39 | 348 | .52948 | .04233 | 0 | 334 | .208 | 59.34 |
| W8 + G8 | 36 | 349 | .53553 | .04924 | 5 | 335 | .231 | 58.81 |
| W8 + G8 plain | 36 | 349 | .53492 | .05561 | 5 | 335 | .216 | 58.69 |
| W4 + G4 | 40 | 347 | .54291 | .03439 | 15 | 333 | .227 | 59.09 |

The unrounded FP32 master scored 348 hits, .52929 loss and .04173 calibration. Every export fell within the existing one-point accuracy and .03-nat tolerance. The W8 + G8 changes comprise two new correct paths, one lost correct path and two different wrong paths. The feedback-free arm also gained one hit with worse calibration. G8 alone had slightly higher loss than the installed bytes in three of the six groups. These are single-seed diagnostic differences on an exposed split.

[Detailed results](results.json) include unrounded masters, export and per-design results, the original rival metrics and the exact flips. Each changed row gives the original four-part sample key and then the incumbent, proposed and teacher class indices. The gradient payload is 13,688 bytes in float32 or 3,438 bytes in signed bytes with four scales. A fully packed four-bit payload would take 1,727 bytes. These are encoded sizes. The simulation quantizes one tensor at a time, with float temporaries, and needs 13,688 extra bytes for residuals in addition to 13,688 bytes of master weights, 27,376 for Adam and 13,688 for the best checkpoint. Concurrent machine load and short runs preclude a speed or process-memory claim.

## What reached the keyboard

[The paired replay](replay.json) verified the installed MIDI, assignments and proposals for all eight previously changed R045 transfer jobs. It called the real planner at the same point on the same draft and reference under every alternative order, keeping both the search limit and physical rejection checks. The selected call was identified by the installed final output, including job 38 with two calls. Each candidate passed the reader, key and whole-hand checks. Control 0 stayed unchanged. The nine requests took 42.77 seconds including counterfactuals. This conditional comparison cannot establish a success rate across the entire transfer panel.

Every FP16 and eight-bit variant, as well as the unrounded FP32 master, reproduced all eight first choices and final hand and MIDI hashes. In case 33 all arms proposed 1–2–1, which the player refused, and delivered 1–3–2. In case 61 the four-bit stress test alone changed the first and accepted hand from 4–3–4 to 5–4–5. Its MIDI remained identical. No model or parent statistics were updated.

## Commands

Run from the repository root. The original sealed player, transfer controls and R045 training arrays must be present. Each fit runs in a separate single-threaded process. The reference runs first to pin all comparisons.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round045/precision
mkdir -p local/round045/precision
for arm in fp32 fp16 w8 g8 w8g8 w8g8_plain w4g4
do
  .venv/bin/python -IB "$D/train.py" "$arm"
done
.venv/bin/python -IB "$D/results.py"
.venv/bin/python -IB "$D/replay.py"
```
