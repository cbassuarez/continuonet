# How many keys return after the hand breathes?

The [R022 movement experiment](../../round022/movement/README.md) gave all
distant changes with 45–250 ms of upper silence the same label. A reduced
arrival on a new register can also be preceded by silence. Keep the old
near, thin, full and breath probabilities intact, then divide the last
probability between one or two keys and at least three. The caller remains
responsible for an explicit clause, candidate feasibility and verification.

## Evidence

Re-extract the original credited ACoRD archive with R022 anchors and labels.
Cross-check every support mask, input feature vector, old outcome and count.
Use the same movement threshold of five semitones and the same 120 ms grip.
Match the 35 annotated and 140 estimated alignments separately. Upper keys
are proxies for a hand. The dataset contains no physiological fingering or
phrase decisions. Keep rejected transitions and count players with no
supported example. Equalize player, work within player, eligible take within
each work, then examples within take separately for each prediction task.

## Frozen comparisons

1. Train on works 1–3. Among distant arrivals having a breath, estimate the
   probability of a reduced grip. Compare a weighted constant with score and
   estimated clock, outgoing grip and two most recent observed joins. Fit
   ridge logistic regression with training-weighted standardization, clipping
   at four standard deviations, and penalties 0.03, 0.3 or 3 on mean loss.
   Keep the intercept unpenalized. Choose by work 4 log loss. Report the
   uncalibrated fit and temperature controls 0.5, 0.75, 1, 1.5 and 2 including
   the constant. Calibrate on work 4 only. Check log loss, Brier loss, five
   fixed-bin calibration error, musician gains and annotated-only reversals.
2. For all distant joins compare a four-way conditional model with the same
   features and penalties, the empirical joint prior, independently fitted
   grip and breath marginals, and splitting frozen R022 current and recent
   mass with the weighted breath prior. Normalize only within the distant
   set. Compare the conditioned breath split with the identical R022 policy.
   Use a cyclic within-take displacement of grip labels as a negative
   control for the split. Do not train on any test label.
3. Separately estimate breath length in the existing 45–250 ms support.
   Compare a weighted training median to weighted ridge regression on log
   duration with the same features and penalties. Clip predictions to the
   support. Select minimum weighted absolute error on work 4. Treat gap
   length as exploratory. Do not choose the size of a printed rest.
4. Freeze choices before loading work 5. No retuning. Keep the fitted split
   only if it beats the constant on dev and test on both log and Brier
   loss, beats the displaced-label null on test and improves at least four
   test musicians. Otherwise use the raw weighted pooled split. Retain all
   coarse masses either way. Keep duration estimates diagnostic unless
   absolute error falls on both reserved works and four test musicians.
   A four-way model that changes existing coarse mass remains diagnostic
   even with lower loss.

## Runtime check

Use the single sealed R024 reader and its normal verification on the
existing C change of register with seed 24034 and clause 4. Test both
instruments and the actual near, shift, thin and breath offers. Verify
that the two properties of each completed move are observed independently.
The predicted distribution must sum to one, aggregate back to the old
coarse policy, and stay unchanged after removing the current and all
later attacks when the available prefix remains intact. Test gaps just
below and on the duration cutoffs, two and three entering keys, a held
key, an unavailable transition and an unsupported gap. This is a candidate
selector diagnostic and no new human acceptance or deployment.

## Additional coarse control before work 5

The parent uses the original floating-point recent policy to decide if
a clause will travel. Keep it as the main coarse comparison, with int8
current and recent coarse controls. Conditioning on a forced distant move
can still use current. The within-breath fit is unchanged. Work 4 selected
current with penalty 0.03 and temperature 1, so calibrated and fitted
predictions coincide. Also report the temperature-adjusted constant as
a stronger diagnostic rival. Recompute the development run and pin
it before opening work 5.
