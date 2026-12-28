# ContinuoNet 1.0.0 · Parameter audit of R183

**R183 contains 30,971 distinct fitted parameters in the selected models.** The normal player uses models with 29,109 of those parameters across the two keyboards, styles, continuations and repeated passages. Optional reader controls account for 600 more. The remaining 1,262 belong to fitted outputs or coordinates that the player drops.

[Component inventory](inventory.csv) · [Machine-readable totals](summary.json) · [Published R183 reader](https://huggingface.co/cbassuarez/ContinuoNet/resolve/ae5fa7f1c5afc6c01bff5bafe5c3ab9137eb84d3/player.zip)

## What counts

Count each fitted coefficient, intercept, bias or learned cluster coordinate once within the selected prediction models. Distinct trained positions can have identical values, particularly after quantization. A fitted value of zero still counts. Fixed reference classes, impossible feature slots, padding, comparison fits and copies of a selected solution are excluded. Models shared across instruments, passes and decision sites count once.

| Model group | Fitted | Dropped by the reader | Optional only | Ordinary playback |
|---|---:|---:|---:|---:|
| Gesture history, pitch, profiles and bar memory | 11,838 | 84 | 0 | 11,754 |
| Voice interaction, ornaments and timing | 4,096 | 658 | 105 | 3,333 |
| Cadence, fingering, pulse, return and other later predictors | 15,037 | 520 | 495 | 14,022 |
| **Total** | **30,971** | **1,262** | **600** | **29,109** |

The last three columns partition the first. **29,709** parameters remain after dropping unused outputs, counting optional controls. Ordinary playback is a count across the selected paths. Specific requests use a subset. Feature correlations, masked choices in a given performance and hand vetoes can further limit what changes the sound. These counts do not measure independent degrees of freedom or listener preference.

The two largest networks have 8,856 parameters for gesture history and 8,320 for recurrent pulse. Another 3,422 predict turn fingering. Together they account for 20,598 parameters. The other 10,373 cover the smaller models, including the four reinforcement adjustments and the earlier-bar selector. The total includes 462 learned cluster coordinates. Excluding those gives 30,509 regression, policy and network parameters.

## Reconciliation

- The 1,177 reinforcement adjustments in the selected file are exactly half of the corresponding reference values. They count once. So do the 91 selected pitch coefficients, the 26 shared entry coefficients, and each float fit stored again in a quantized representation. The unused transfer arm repeats 126 lower-hand coefficients. The inventory omits the arm entirely.
- A comparison stored only for evaluation contributes zero. A fitted baseline that enters a live probability still counts. For example, the lower-ornament policy divides by a clock prediction calculated from 48 coefficients. Removing that denominator changes the score.
- The older bar-memory weights are overwritten before scoring. The selected TAVERN base fit and its separately trained residual each supply 364 coefficients. Their sum is computed at runtime. The constant prior adds seven intercepts. No zero-filled storage around those intercepts counts.
- Three of six slots in the ranked placement vector are padding. The joint training arm fits only duration, downbeat and pulse. Four more slots encode a 12/8 indicator in the dance model restricted to 3/4. That flag cannot fire. Both masks are checked separately from learned zeros.
- The 1,262 discarded parameters comprise 84 unused profile coordinates, 621 early voice predictions superseded by later predictions, 37 unused or overwritten cadence outputs and 520 coefficients for five auxiliary pulse outputs. These belong to the selected fitted models and are omitted from both playback figures.
- The 600 optional parameters cover sustained-key recall (105), movement and clause offers (180 + 23), ranked allocation (3), opening history (92), return contrast (5), dance pulse (170) and arrival answers (22). These require explicit reader controls.
- The inventory records 6,230 empirical table cells and 288 calibration or preprocessing entries separately. This is a selected inventory of auxiliary values, not a count of all numeric observations. The 9,166 indexed windows and their 29,240 notes, source probabilities, code, tuning constants, rule checks, sample measurements, quantization scales and test material do not inflate the parameter count. Later changes to how the harpsichord holds and releases keys can change a performance without adding any parameters.

## Storage and precision

The 478-member reader is **2,716,899 bytes** compressed and **11,630,312 bytes** unpacked. It contains 67 files with selected parameters. The download also carries code, retrieval examples, credits, older alternatives and verification material. The separate browser runtime, instrument samples and demonstration video are outside these sizes.

| Representation in the reader | Parameters |
|---|---:|
| Signed 8-bit quantization codes | 13,128 |
| Binary 32-bit floating point | 9,062 |
| Binary 64-bit floating point | 2,267 |
| Decimal numbers in JSON or Python | 6,514 |
| **Total** | **30,971** |

Some signed codes are serialized as text. The table describes their quantization, not the number of bytes in the file. The player rescales them for floating-point arithmetic. Textual floating-point values are reported separately because their spelling does not establish the training precision.

## Reproduce

Use Python 3.14 with NumPy 2.4.2. Run the audit from the directory containing this report.

```sh
python -IB audit.py /path/to/player.zip
```

The audit requires SHA-256 `83c36fb0ada0b8db32fcabeb294490c05c0130bd9c6615272fef6ae52bfca919`. It reads the fixed archive into a temporary directory, verifies coverage of 115 JSON, 13 NPZ and one binary data file, inspects embedded fits in source, and compares the recomputed inventory and totals byte for byte. It executes no code from the player. Pass `--out /path/to/results` to write the two reports separately.

[Base models](base.py), [voice and timing models](models.py) and [later predictors](rounds.py) identify the selected arrays and cite the code paths. Selection is an explicit source review of this release. A future model needs a fresh review. Opening a file or evaluating a diagnostic forecast alone does not establish use.

Two further checks execute selected code from a verified extraction in isolated processes. For the native test, put the archive beside the extracted directory and name it after the directory with a .zip suffix.

```sh
python -IB test_models.py /path/to/player --native
python -IB verify_rounds.py /path/to/player
```

The native check perturbed the 658 discarded voice and cadence coefficients. The three trial performances retained their MIDI hashes. Changing an active pulse intercept altered all three. The pulse check perturbed all 520 auxiliary coefficients over 12 steps. The auxiliary values changed while the rhythm probabilities and recurrent state stayed identical. Passing a second argument pointing at the source repository's pretrain directory also reconciles the later-predictor subtotal against the earlier inventories. These targeted checks supplement the source review.
