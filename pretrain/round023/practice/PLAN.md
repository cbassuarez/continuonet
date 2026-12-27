# R023 · Spend the same ornament budget on better positions

Frozen before fitting. The existing MR05 aggregate counts and downbeat comparisons have been read. The inherited work split tests this component, with no claim that the repertoire is new to ContinuoNet.

> I want the player to spend a fixed number of available ornaments where an upper part can move. I might hear a clearer difference just by preferring long notes or bar starts. Can the written bass teach a better ordering across pieces, and can that help when one of the musicians is absent from training? Keep my ornament amount, light figures and off switch intact. Preserve the seed. Let me compare the same phrase in each school and instrument before drawing conclusions about musical quality.

## Decision and rivals

I will rank opportunities before the player performs. A position can still be declined. Count eligible slots surviving the existing lottery for this seed, using `default_rng([seed,5])` on all slots. Keep that many eligible slots in descending order of score minus logit of that same draw, with index breaking ties. A constant score must recover the original indices exactly. A marked light slot stays omitted through repeats and the finish. Off and full amounts retain their original sets. The host owns these operations. The portable component returns scores only. None of these observations licenses a school-specific rule, instrument transfer claim, more ornaments in total, or a preference for a particular cadence.

The data are sparse. Use MR05 ACoRD single-harmony matched spans, excluding figure changes where placement is uncertain. Train on its broad upper mobile flag, which covers short approaches, returns and shakes and can include ordinary voice leading. Separately test the strict compact screen, a host-present subset and manually aligned takes. Keep repeated observations together within work. Works 001–003 train, 004 development, 005 held. Check every player by refitting without their training takes. Keep takes with no detections in the audit. Exclude those from ranking comparisons.

Train nested, regularized pairwise logistic regressions on positive versus negative spans of one take. Weight each contributing work equally, then each contributing player and take equally. Minimize mean softplus loss plus 0.05 times the squared coefficient norm. Use 20 Newton steps from zero without tuning. Test the following rivals.

1. Existing lottery with constant score, then written time alone, log2 of duration in quarter notes bounded to ±3. A constant bpm cancels from within-take comparisons. No performed duration is visible.
2. Metrical phase alone, downbeat and denominator pulse, then time and phase together.
3. Time and phase plus a marked figure, a step to the next written bass and a root-like motion of +5 or −7 semitones. No future played event, realized host, title or player identity.
4. The full model trained after shuffling mobile flags within takes at seed 23051.

## Tests fixed in advance

Primary ranking metric is pairwise cross-entropy. Also record concordance with half credit for ties. Evaluate actual placement by recall of observed positive slots, averaged equally across amounts .25, .50, .75 and 256 matched seeds 23000–23255. Break out exact selected counts and each amount. Report per-player results, training versus held loss and player-disjoint results. Check permutation as a diagnostic. Score repeated positions as repeated observations, never as independent evidence.

The full ranker must beat the constant, shuffled, time, phase and joint time-and-phase controls on pair loss in both evaluation works. The joint model must beat the same controls except itself. Either simple model must beat constant and shuffled. Require recall above the current lottery, compact pair loss below constant and a strict majority of held contributing musicians improving pair loss over constant in the player-disjoint check. Require these on both evaluation works. Choose the richest passing model. If both simple models pass, choose lower development pair loss, breaking ties toward time. Otherwise retain the lottery. No refitting on development or held works.

Check transfer separately on DCML Couperin written marks from MR05, grouping simultaneous voices on a fresh bass attack once. Derive durations from the lowest written staff within segments. Report signs on fresh upper attacks at those positions, by collection split. Keep the source's prelude exclusion. This check has different labels and no authority to tune or override a performed choice. Retain all failed comparisons. Release and listening decisions remain separate.
