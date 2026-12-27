# Post-hoc check of the R030 streaming results

The saved logits imply **11.22 expected gate switches** across 679 eligible rows. Thirteen crossed the recorded draw. Five pairs were withheld and two issued pairs lacked a distinct interior note. The remaining **six contrasts span five target seeds**. Both lag-sixteen contrasts used seed 320030 on different grounds.

| Lag | Scheduled | Eligible | Expected switches | Recorded switches | Both sides offered | Distinct interior note |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 768 | 341 | 6.14 | 7 | 5 | 4 |
| 16 | 768 | 338 | 5.08 | 6 | 3 | 2 |
| Combined | 1,536 | 679 | 11.22 | 13 | 8 | 6 |

Ten source requests declined and 847 lacked a free gate. All six separate same-activity controls retained the same result.

| Lag | Scheduled seed blocks | Eligible blocks | Expected blocks with a switch | Recorded blocks with a switch | Blocks with distinct notes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 96 | 80 | 5.70 | 7 | 4 |
| 16 | 96 | 82 | 4.71 | 5 | 1 |
| Combined | 96 | 82 | 9.37 | 12 | 5 |

Every row with the same target seed reuses the identical three Gumbel draws across instruments, lines and lags. Row expectations add regardless of dependence. The second table integrates each seed's joint switch regions to count it at most once, including across lags. Its combined row therefore requires a fresh calculation. The joint distribution's expected multiplicity reconciles with the individual [analytic marginals](marginal.py) within 1e−11 for every seed block.

This [post-hoc check](POSTPLAN.md) holds the saved opportunities and logits fixed. A new draw in the actual player can also change eligibility, retries, timing or subsequent contacts. The comparison predicts only gate changes. It establishes neither independent replication nor an expected count of audible changes.

Run `.venv/bin/python -IB pretrain/round030/power/post.py` from the repository root. [The calculation](post.py) verifies all 16 local cue files against [the original results](../results.json), reconstructs each taped winner, checks the shared noise, and reconciles each paired replay. [Counts and hashes](post.json)
