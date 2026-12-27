# How much of the hand does the player need to see?

On six withheld bass shapes, knowing what the other fingers are doing raised the first choice from **289 to 348 of 421**. With the three target finger assignments hidden, the target is the ordered sequence of fingers on the principal, neighbor and return. The labels are mechanically verified assignments made by the earlier solver. The test measures how well we can recover those assignments. Other solutions can be playable.

## Data

[The inventory](../inventory.py) verifies the local R040 index and checks the bytes of the stored drafts before reading the first plan. [The extractor](data.py) uses the right hand from 384 distinct original synthetic MIDI performances. It found 4,954 three-strike windows in one voice with a semitone or tone out and back. It removed 35 that switch fingers on a held key, 1,797 outside the ordered finger family, and 219 that run beyond this harmony. The remaining 2,903 may overlap within a longer figure.

The [split](split.json) uses the entire first statement relative to its opening bass pitch, modulo twelve. Different transpositions, clocks, endings and instruments of the same design stay together. Sorted by digest, 21 shapes supplied 1,736 training windows, seven supplied 746 development windows and six supplied 421 held windows. Eleven identical feature vectors occur in multiple partitions. On the 405 held rows with features absent from training, the first choice improved from 279 to 334.

[The 15 local features](../fingers45.py) describe pitch, direction, black keys, time spans, gaps, register and the position in the chord. The other 60 come from the five fingers. For each, the learner sees occupied pitches during the three notes and the nearest contact on each side within half a second. The target strikes are removed before this calculation. The entire unplayed hand is available at inference, including the following contact. A downward step reverses the finger axis. In either orientation there are 30 ordered paths. These can change finger when the principal returns.

## Fit

[Training](fit.py) uses one hidden layer with 32 tanh units and a softmax, seed 4501, 40 epochs, batches of 128, Adam at .003 and the epoch with the lowest development cross entropy. The shuffled control permutes training targets only. The complete model has 3,422 parameters. Its training loss at epoch 39 is .291 nats. There is a substantial gap to the held loss.

| [Results](metrics.json) | Correct | Loss in nats | Calibration error |
|---|---:|---:|---:|
| Shuffled training targets | 111 | 1.96027 | .01708 |
| Local features | 289 | 1.07926 | .05386 |
| Other fingers included | 348 | .52929 | .04173 |
| Signed byte weights | 348 | .52969 | .03798 |
| Four-bit levels | 341 | .55968 | .04865 |

Each of the six held groups improved with hand context. The byte export keeps one scale per output column and floating biases. It takes 9,343 bytes in JSON. At runtime matrices expand once into float32. The timing for one forward call alone was 2.44 microseconds against 2.49 for the float reference on this machine. Neither the feature extraction nor the physical checks are included. No first choices changed at eight bits. At four-bit levels 28 changed and both acceptance limits failed. This test measured levels without packing nibbles.

The [backpropagation checks](../precision/README.md) compare mixed operands, training with quantized weights and quantizing actual gradients before Adam. The [performance control](../transfer-control.json) holds the gesture and search rules fixed. The trained ranking changes two final hand assignments relative to legal paths sorted by cost. Both strategies produce the same eight audible changes. We have evidence of better imitation, with no evidence here that choosing the learned placement sounds better.

## Reproduce

Use the verified R040 local intent directory and R044 parent. Run the following from the repository root.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p local/round045/learn
.venv/bin/python -IB pretrain/round045/learn/data.py
.venv/bin/python -IB pretrain/round045/learn/fit.py
~~~

The six array digests and exported file digest are the reproducibility checks. Timings vary across machines.
