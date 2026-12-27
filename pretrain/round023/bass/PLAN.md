# R023 · How long does the bass hold?

Written after the matched arm comparison and before looking at the release distribution or fitting coefficients. The short light F and its longer counterpart are known diagnostic examples. Neither contributes training data. Earlier studies used these works for other targets.

```text
I have just played a light F with a sixth above it. The previous movement
altered the hand's timing. Before I strike the E, how much of this F would
I normally sustain? Compare the written span and bass direction with what
the player has actually been doing. A short release might simply be one
musician's articulation. Require the signal to travel to another work and
another musician before considering a listening experiment.
```

## Observations and scope

Use physical note-on and note-off from the locally authorized ACoRD MIDI and the project's pinned alignment. Require the MR05 exact pitch and onset match at both anchors, contiguous score time, a strictly positive duration, and the existing 0.16 to 2.5 seconds per quarter alignment guard. Include multi-figure bass attacks once. Skip unobserved anchors, grace interpolation, rests, and terminal notes. Count skipped spans and overlaps. The target is min(1, note duration divided by time to next attack), so the fraction is fully observed when that attack arrives. An overlapping key contributes 1 without consulting its later release instant for the feature. History resets on an unobserved span, rest or take boundary. Automatic alignment can mistake a crossing for a bass. Report manual-alignment sensitivity.

Bin edges are 0, .25, .50, .70, .80, .90, .975 and 1. A value on an internal edge enters the higher bin. The known 319/1440 and 1217/1440 examples motivate examining both the short tail and a dense upper range. Record calibration at the first threshold in particular. Use the whole distribution as the primary task.

## Fixed fit and falsifiers

Use works 001–003 for training, 004 for development and 005 for a held-work check. Refit the same specification seven times with each evaluated musician absent from training. Weight work, player within work and take within player equally, then positions equally. No identity, observed current duration, realized tempo or upper action enters the input.

Train tiny seven-way softmax distributions with mean negative log likelihood, fixed .003 ridge on slopes in standardized units, .0001 ridge on intercepts. Center and scale on training only, floor scale .2. Use full batches with the same optimizer and stopping tolerance for every arm. No coefficient or threshold search. Include a pooled intercept, log2 written quarters clipped to ±3, then add downbeat and denominator pulse, then signed and unsigned bass motion clipped to one octave, repeated pitch and leap above a fourth. Distinguish direction, not harmonic function. Compare the complete score model to the same fit with one, two and four prior observed gates. Each lag supplies centered gate, short-tail indicator and presence. Disable missing positions.

For the matched negative control, permute whole lag vectors within the same work, player, written position and available history length across takes at seed 23052. Rotate shuffled groups with at least two observations to avoid fixed points. Count support. Train the shuffled arm on those vectors. Also evaluate each frozen history arm with permuted evaluation histories. Keep the target and score intact throughout. Report full-history comparisons on common support. The control can retain stable player and score effects.

Report mean bin loss in nats, ranked probability score, short-tail calibration and reliability, top-bin calibration, per-player reversals, exposure bounds and count of matching score conditions. The mean estimate uses training within-bin means. Score arms must beat all simpler arms in bin loss on both evaluation works. For a history arm also require gains against every shorter arm, shuffled training and its own permuted inputs on both works. Require lower ranked probability score than pooled and a strict majority of player-disjoint gains over pooled for score, or over score-only pitch for history, in each evaluation work. Choose the richest passing arm, otherwise pooled. Every failure remains visible. A pass supports a diagnostic predictor. No change to playback, no historical-school conclusion, and no claim that an uncommon event is invalid.
