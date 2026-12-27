# Which attacks arrive together?

[Screen and source rule](PLAN.md) · [Inventory and credits](inventory.json) · [Locked comparison](LOCK.md) · [Losses by work](results.json) · [Sensitivity](sensitivity.json)

We can predict a little about whether several fresh upper keys will be played together by looking back at which groups were just played. Clusters of joined keys matter. How far back to look is less clear.

[Extraction](extract.py) uses the local R054 inventory of 157 public domain or CC0 editions. Exclude BWV 988 by catalogue and omit four editions with matching transposition-invariant 17-attack signatures across partitions. A match is a conservative reason to drop a piece. It can also result from a common sequence. No supplied listening material entered this study. Only counts of binary histories and source credits need to be retained.

A positive means two or three simultaneous new upper-staff notes within an octave in an otherwise clean chain. The spacing in the score identifies comparable moments for the study. It supplies no pulse or spacing to the player. The lower staff need not be a held bass, the upper staff need not be one hand and the passage need not be an arpeggio.

[Fit](fit.py) estimates a regularized logistic model on 27,608 decisions, 1,030 joined, in 86 work groups. Adapt it to occasions where the top note changed between the last two attacks. This keeps 27,213 decisions and 975 positives. Features include up to eight earlier group sizes reduced to single versus multiple, missing flags and products at lags two to four. Work groups have equal total weight. The browser [coefficients](group62.json) use one signed byte each plus a common scale. The clock and the key choice are separate decisions.

| Motion subset | Catalogue test | External test |
|---|---:|---:|
| Groups and decisions | 18 / 5,899 | 4 / 1,533 |
| Positive decisions | 112 | 124 |
| Constant loss in nats | .127864 | .431816 |
| Best simple rule | .065383 counting recent joins | .190757 three-group logit |
| Frozen / motion only | .065243 / .065310 | .189690 / .189106 |
| Adapted / signed byte | .065301 / .065293 | .189307 / .189394 |
| Informative wins against best simple rule | 9 of 13 | 2 of 3 |
| Byte-weighted predicted / observed share by work | 2.88% / 2.46% | 11.54% / 13.31% |

Both locked comparisons passed narrowly. No held classification changed at 0.5 on quantization. Differences in sampled decisions remain possible. On all decisions, adapted loss is .069914 and .184670, below the pooled .135763 and .426396. The two-group alternative failed its own threshold.

The [post-test check](sensitivity.py) keeps each complete work group intact. Dropping one test group can reverse the advantage of eight strokes over the simpler rules in **both** partitions. With 32,768 group resamples the central 95% gain ranges are −.00734 to .00620 and −.02002 to .02248 nats. Evidence for using some recent history over the constant rule is much stronger. The frozen fit wins on catalogue material and the from-zero fit wins externally. We cannot credit fine-tuning for a robust improvement. Four external groups leave high uncertainty. Treat this as a small test of a transferable grouping prior, with conservative physical vetoes in the player. The [recorded contact survey](../contacts/README.md) could not justify a learned frequency for arpeggiando on its own.
