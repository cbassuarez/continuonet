# R092 · A neighbor over a rolled chord

[Listening decision](../round095/README.md) · [Musical question](PLAN.md) · [Fitting choices](FIT.md) · [Contact counts](contacts.json) · [Selection](choice.json) · [Checks](checks.json)

The first D minor comparison was tight near the start of each reading. The hand had only 37.8 ms from the rolled B♭ to F within G–F–G. The separate E–F–E–D turn comes later. Preserve that later melody. The choice to let the rolled key speak first comes from this listening problem.

## What the player learned

The [licensed ACoRD timing alignments](../round059/contacts/README.md) give 164 short neighbor returns in 35 takes from four players and three training works. Work 2 accounts for 135. Count both directions, reject longer alternating chains, and check the pitch in between for a whole step. These are single returns in a higher register. The screen alone cannot identify a historical ornament, assign a hand or prove that a supporting note belongs to the same voice. Only one opening example met the interleaving test at 110 ms. Both personal listening references are excluded throughout.

Use equal weight by work, player within work, take and observation. Predict the two log intervals separately. The constant estimates are about **145 and 142 ms**. Mean error across excluded works was .3174 for the constant, .3523 with melodic context, .3554 with the preceding figure, and .3238 with support. Each contextual model beat the constant on one of the three works. The support variant did better by player (.3235 vs .3507) and on the two later checks (.4029 vs .4502 across 15 returns and .4174 vs .4786 across 138). The [selection rule](fit92.py) kept the simpler predictor. These sparse data do not support learning an amount of clearance for a special case.

The two intervals provide a reference for the existing short figure. Keep the spread, its onset and the first principal. Increase spacing under close interleaving, at most partway toward the reference. Return to a sounding chord tone with at least 115 ms left. Long shakes and continuous arpeggiation never enter this calculation.

## Why this prototype stopped

The first [pressure comparison](spacing92.json) found a false alarm after chord placement changed the order of attacks. Once scheduled, a supposed 8 ms clearance was already 90 ms. This version also moved an unrelated later D by about 42 ms in the listening example. [R093](../round093/README.md) moves the decision to the trial keyboard. Rebuild commands and final tests are in [R095](../round095/README.md).
