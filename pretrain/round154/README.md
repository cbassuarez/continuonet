# R154 · Returning to a key in broken harmony

[Musical question](PLAN.md) · [Fit rules](FIT.md) · [Edition roster](../round098/editions.json) · [Development](development.json) · [Decision before validation](LOCK.md) · [Validation](review.json)

**Keep this fit out of the player.** Within a three-key figure, the chosen four-position predictor improved the work average on the first panel. The separate composers provided just one suitable triad decision. On the small set of later editions the model was worse. A little more local context helped some works. The evidence is too narrow to treat that as a portable registration or direction rule.

## Task

The existing screened keyboard editions provided 6,845 choices across 60 fit work groups, including 1,289 on close triads across 44 groups. After three keys are known, suppose the next movement stays on those keys and continues in equal written values. Does it go back to the penultimate key or to the third one? A change to a different register, interruption, repeated key or new harmony goes in a separate count. We cannot infer how long to play a figure from this conditional choice. The upper staff is only a proxy for a right hand. No recorded performances, private references, reserved studies or model outputs entered this fit.

Use the [fit](fit-counts.json), [work](work-counts.json), [composer](composer-counts.json) and [later](check-counts.json) support tables for the full distributions. The fit pool includes just 53 inside-triad decisions after an exact circuit of three positions twice. 45 come from one work. The corresponding counts in the three subsequent sets are seven, zero and zero. Repeated contacts within one work provide little new independent evidence here.

## Validation

Mean natural log loss with one vote per work containing decisions. Smaller is better. The last two columns use the four-position forecast rounded to a byte for each reachable relative-rank history.

| Panel | Decisions | Works | Last two | Four | Byte | Byte minus last two, 95% work resampling interval |
|---|---:|---:|---:|---:|---:|---:|
| Other works | 1,515 | 19 | .601 | .568 | .568 | −.077 to .006 |
| Other works, triads | 406 | 16 | .714 | .669 | .669 | −.119 to .019 |
| Other composers | 357 | 8 | .624 | .590 | .591 | −.115 to .021 |
| Other composers, triads | 1 | 1 | 1.159 | 1.178 | 1.185 | Too few works |
| Later editions | 163 | 7 | .650 | .699 | .699 | −.006 to .105 |
| Later editions, triads | 9 | 3 | 1.136 | 1.470 | 1.471 | −.059 to 1.038 |

Seven of the sixteen first-panel triad works improved and nine lost. Capping duplicates left 91 weighted examples there, with .677 falling to .638. The corresponding full composer result went the other way after capping, .626 to .636. The lower-staff composer and later checks both lost. The table exposes all ablations for audit. No second predictor was chosen from these results.

## Reverse pass and export

357 parameters, eight hidden units, a twelve-position window and independent gates. The [gradient implementation](network154.py) agreed with central differences to within 6.2 × 10⁻¹¹ on a padded double-precision example. Rounding the state adjoint to signed bytes at each reverse step gave cosine .999990 there. Matrix products and optimizer state stay floating point. That check did not predict transfer. In five training folds, mean loss across the all-position and close-triad tasks was .5530 for the twelve-position run, .5666 with byte reverse steps and .5678 after adapting the latter to compact triads. Four-bit export of the floating-point twelve-position fit changed 508 of 6,845 binary choices, eight-bit export changed 27. The two-position network with grip widths was competitive at .5379. Four-position counts won under the locked procedure at .5344.

## Reproduction

Use the original locally cached R098 editions and a single numerical thread. From the repository root use `.venv/bin/python -IB` with each file in this directory, in order. First run `observe154.py fit`, then `replay154.py` and `score154.py` without arguments. On a clean local cache the replay restores the fitted weights only after validating their digest. Then run `observe154.py` separately for `work`, `composer` and `check`, followed by `score154.py review` and `verify154.py --all`. The last check repeats all fits and verifies stored weight and report hashes in this environment. Weights and relative histories stay local. See [R098](../round098/README.md) for provenance and reuse limits.
