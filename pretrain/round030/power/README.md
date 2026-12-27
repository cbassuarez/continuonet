# R030 · One changed attack pattern eight or sixteen events back

**The original stroke test had little chance of detecting a winner change.** The 32 strict [R027 stroke comparisons](../../round027/earlier/README.md) share just 16 distinct draws. Holding exact gate inputs and histories fixed and resampling shared noise gives a **17.01%** chance of at least one changed winner across the panel, or **15.69%** for entering or leaving ornament specifically. No strict change crossed the original taped draw. A changed gate can still produce the same contacts after the player's later decisions.

| Lag | Strict pairs | Distinct gates | Mean change in correction | Mean switch chance | Chance of any switch | Gates for 80% / 95% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 21 | 11 | +.13567 | 1.280% | 13.22% | 125 / 233 |
| 16 | 11 | 6 | +.08786 | .921% | 5.41% | 174 / 324 |

The last column assumes independent draws at the observed average probability. It counts **eligible distinct gates**. New seeds can change the earlier music, timing, available ornaments and eligibility. These estimates concern detection of a discrete switch under fixed scores. They provide no statistical test of a listener preference or a general stylistic effect.

## Coverage and controls

The [plan](PLAN.md) reuses the 64 original harpsichord readings across two original exercises. The archived R027 reader produced 239 eligible distances across 175 positions, with 166 distinct seed and slot combinations. Of 49 stroke requests, 32 passed. Four changed the MIDI but preserved the old flag and gave zero change at the later gate. The other 28 changed the flag, with 26 preserving all outside fingers. Some edits reach more than one target and several edits on one grip produce the same bit. All strict changes came from a single exercise and took an observed zero to one. Zero means no qualifying upper strike in the specified central window. A sounding chord may still be present.

| Mean probability of changing any winner at a strict site | Lag 8 | Lag 16 |
| --- | ---: | ---: |
| Silent old bit → active old bit | 1.280% | .921% |
| Silent old bit → neutralized cue | .639% | .460% |
| Observed history → whole activity history neutralized | 4.624% | 6.653% |
| Observed history → no recurrent correction | 7.848% | 11.063% |

Neutralizing a bit gives its centered feature value zero while preserving duration, meter and pace. Full paired differences vanish exactly under recent-only, timing-only, earlier-muted and cue-muted controls. The much larger sensitivity to removing a whole history includes other events and cannot be attributed to the selected cue.

The [wide screen](gates.json) allows a hypothetical flip at every eligible target. Its [combined estimate](overlap.json) rises to 91.13% detection. Two original lag-eight draws would switch between free and ornament. Neither had an accepted earlier stroke changing that bit. Expanding this screen alone would overstate musical opportunity. A stronger experiment needs more independently verified earlier changes and a new physical check after each later solve.

## Performed histories

The [ACoRD study](acord.json) reconstructs all 8,586 R026 targets from 175 takes. Each row already has four contiguous predecessors. Require an unbroken stream of individual bass intervals with shared anchors back through the selected old observation. Compare the observed bit and its opposite, preserving all other inputs, including the original summary regression's older cue covariate. This isolates only the byte recurrence. ACoRD's original prediction is binary central upper activity. Human performances supply no three-way player logits.

| Work | Contiguous at 8 / 16 | Same written at 8 / 16 | Mean binary switch at 8 / 16 |
| --- | ---: | ---: | ---: |
| 1 fit | 1,762 / 1,210 | 74 / 42 | 1.50% / 1.19% |
| 2 fit | 678 / 298 | 0 / 0 | 2.91% / 2.28% |
| 3 fit | 1,832 / 1,249 | 60 / 0 | 1.43% / 1.25% |
| 4 development | 548 / 48 | 0 / 0 | 2.32% / 2.56% |
| 5 test | 688 / 0 | 0 / 0 | 2.66% / unavailable |

There are 5,508 and 2,805 contiguous histories. Requiring matching bass, duration, meter, beat and figures leaves 134 observations across five written sites and 42 across two. Within a given player's takes at a site, the old flag varies in just 2/32 and 1/11 player-site groups. Neither held work supports this exact match. Even the 62 looser R025 preferred lag-sixteen matches on work 5 all encounter an intervening reset. The observed windows support a numerical sensitivity analysis only. They cannot establish what a musician would do on a ground return.

## Exact shared-noise marginal

[marginal.py](marginal.py) accepts finite natural logits. For two vectors \(a,b\), use one independent standard Gumbel \(G_j\) per option, shared across vectors. Then \(E_j=\exp(-G_j)\) are independent unit exponentials. Given \(E_i=t\), option \(i\) wins both when every other \(E_j\) exceeds \(t\exp(\max(a_j-a_i,b_j-b_i))\). Integration gives

\[
 C_i = \frac{1}{\sum_j \exp(\max(a_j-a_i,b_j-b_i))},\qquad
 P(\mathrm{switch})=1-\sum_i C_i.
\]

`coupled(a,b)` returns unconditional diagonal masses `stay`, exit and entry masses per option, both softmax marginals and total `switch`. Summing exit and entry for class 2 gives the chance of crossing the ornament boundary. The implementation uses relative exponentials for small edits. For the same seed and slot across two lags, all alternatives share the original correction. Their scores are affine in a single offset. A winner at both extremes wins at every intermediate offset. The [additional overlap check](overlap.py) therefore compares only the extremes, using the first exercise in panel order where exercises reused a stream.

## Reproduce

The [gate reader](gates.py) observes the original head's return through Python monitoring, retaining the exact probability list identity to distinguish discarded retries that round to the same probabilities. It reconciles the taped draw, ordinary MIDI, fingering, changed source digests and every strict label. No model was fitted. No later solve, player edit or audio comparison was performed. [Historical extraction](acord.py) uses only the pinned local inputs, prior regression and recurrence. Individual gate traces stay under ignored local storage.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=pretrain/round030/power
for step in gates overlap acord test_power
do
  .venv/bin/python -IB "$d/$step.py" || exit 1
done
```

[ACoRD](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) supplies the historical timing evidence. These derived statistics retain [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). See [project credits](../../../player/SOURCES.md). No source scores or note sequences are distributed.
