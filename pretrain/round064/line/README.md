# What should follow a moving note?

The previous eight movements help predict the next direction. The [selected model](line64.json) is a 16-unit recurrent network with 515 signed-byte entries and five floating point scales. It takes relative movements only. It estimates whether the hand will keep going, touch the previous key again or turn to some other key. This evidence does not decide when a keyboardist should roll a chord.

[Screen](PLAN.md) · [Counts](inventory.json) · [Credits and exclusions](../../round062/written/inventory.json) · [Protocol](LOCK.md) · [Training](trained.json) · [All comparisons](results.json) · [Sensitivity](sensitivity.json)

## Evidence

From the local public domain and CC0 score bank, retain 153 editions after the existing catalogue and near-copy exclusions. Count connected, equal-value single-note attacks in the upper staff. Split at rests, changes of written duration, repeats of a key, leaps over nine semitones and ambiguous notes. Omit explicitly arpeggiated bars. Keep relative interval counts by work, with up to eight earlier movements. Neither supplied recording nor any extracted observation of it is part of this experiment. The written material can include melody and uses familiar splits.

[Fit](fit64.py) uses 23,439 decisions in 86 work groups. Half the sampling probability is uniform over works and half over decisions. Use the same schedule for two- and eight-movement networks with a common hidden size. No key, chord, tempo, future movement or label is visible to the forecast. [Evaluation](evaluate64.py) weights works equally. The scores are negative log likelihoods in nats, lower is better.

| Model | Training | Other works (5,070) | Other composers (1,212) |
|---|---:|---:|---:|
| Fitted base rates | 1.052 | 1.016 | 1.033 |
| Two-movement counts | .955 | .939 | .936 |
| Interpolated counts through eight | .625 | .920 | .937 |
| Two-movement network | .947 | .911 | .922 |
| Eight movements, full precision | .809 | .873 | .824 |
| Eight movements, stored as bytes | .809 | .873 | .823 |
| Rounded gradients and stored bytes | .810 | .872 | .824 |

The large gap between training and held loss for the long count table argues against deploying that table. The byte network won on 15/18 other works and 4/4 groups by other composers against the best short comparator in each partition. Its average advantage remained positive when dropping any one group. Directly training on the 7,977 cases after skips did best on skips (.859 and .704 in full precision), ahead of adapting after broad training (.900 and .718) and keeping the frozen fit (.910 and .721). Both specialized fits worsened overall loss. The count table also edged the frozen network on held-work skips. Restricting the forecast to same-triad transitions leaves 221 and 55 decisions. One group owns 34 of those 55. These subsets do not support style-specific claims.

The [backward pass](train64.py) matched central differences on all 83 parameters of a smaller network. A separate simulation rounded the feedback across each recurrent step, gate gradients, output errors and accumulated parameter gradients to signed bytes. It kept floating-point master weights, Adam state, forward activations and products. It passed the accuracy comparison, without consistent superiority over ordinary training. The selected reader uses the model trained with full-precision gradients and stored at signed-byte precision. The network decodes parameters at load. These results imply no measured speedup or reduction of training memory.

## Is the model simply recognizing a fragment?

Among full-length histories absent in training even after reflection, compare the short network with the selected one. Work-averaged loss falls from .927 to .876 on 1,795 observations and from 1.014 to .638 on 368. Replacing the earlier six intervals with a training history ending in exactly the same latest two movements increases average loss from .837 to 1.140, and from .641 to 1.173. The replacement and novelty subsets differ. These are descriptive checks, independent of fitting.

Separately, on the existing ACoRD performances, require fresh single attacks 77–236 ms apart over an undivided bass with no intervening upper attack. A 24 ms simultaneity window leaves 159 decisions by four musicians after at least two intervals, 24 after four, and **none after eight**. The aggregate losses of 1.103 and 1.060 over all 159 give very little direct evidence for long memory in real continuo playing. Do not infer a historical practice from this check. [Effect in performance](../move/README.md).
