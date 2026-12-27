# R022 • Fixed budget study of capacity, corpus size and precision

```text
I want to know whether a larger network can generalize the choice of
upper-line subdivision, whether repeating a small bank buys as much as
adding works, and which arithmetic I can compress while preserving its
choices. Keep the same input information and target. Use the existing
training and development work groups exclusively. Hold any capacity
increase if it does not beat the smallest model at both seeds without
an increased generalization gap of more than .03 nats. Treat every
result as development evidence and leave the candidate unchanged.
```

## Design fixed before the first run

Reuse [the R022 task](../cadence/PLAN.md), the same two training stages, data filters, labels and 40 fixed scales. Do not expand any S01 test work or consult any transfer corpus. Keep the deployment candidate and the preceding fit frozen. These are fractions of known research material. The exercise does not add music.

Take nested 3, 25 and 247 training works by sorting the SHA-256 of seed, slash and work ID for seeds 2301 and 2302. Couple each draw to one optimizer seed. Train widths 20, 200 and 2000 at every fraction. Widths change capacity by approximately 10× and 100× from 883 parameters. Each fit gets 12 passes of non-semitone pretraining then 10 of semitone fine-tuning at full precision for the chosen numeric type (float32). Use batch 384 and AdamW. Scale each learning rate by the inverse square root of the width ratio from .006 and .0025. Keep all endpoints, including worse ones. There is no epoch selection. The learning-rate prescription is a possible explanation for any failure. Log equal-work train and dev losses at epochs 1, 3, 6, and final in each stage. The primary development metric is mean per-work loss on descending diatonic semitones after adaptation.

Two controls use the smallest network. First match the full run's update count by repeating 3 and 25 works to the exact number of training windows at each stage. A larger work study can then be compared to the same number of examples drawn from a smaller inventory. Second quantize the per-tensor backward gradients to symmetric int8 with an error buffer before updating float32 AdamW state on all training works. Retain float32 master weights and gradient computation. Compare with ordinary training. Measure the relative error and retained mass of these quantized gradients. Quantized gradients alone cannot establish faster arithmetic or lower total training memory.

Quantize all final full-inventory models for inference. Compare per-output-channel int8 weights and floating activations with int8 weights and int8 activations, integer matrix products, float32 biases and tanh. Use fixed input and hidden ranges ±4 and ±1. Reload saved bytes, check the same examples, compare mean log loss, argmax disagreement, posterior drift, and work-level reversals. Recommend further testing only if argmax disagreement is at most 1%, loss penalty at most .005 nats, and mean absolute probability change at most .005 across both seeds. For backward quantization require both runs within .005 nats of ordinary training. No player or browser changes. Claims apply to this isolated three-class network.

Single-threaded BLAS, bounded batches, two seeds, 24 fits. Validate an analytic gradient against central differences in float64 and verify float32 agreement. Preserve the exact split identities, compact artifacts and reproducible command. Plotting a three-point curve cannot identify an asymptotic scaling law. No extrapolation.

**Dimensional correction before fitting.** The dry gradient check found 42 input columns in the already frozen cadence encoder, two more than counted above. With 42 inputs the baseline has 923 parameters, then 9,203 and 92,003. No changes to features, training schedule, controls or criteria.
