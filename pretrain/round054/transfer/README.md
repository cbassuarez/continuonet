# Does older touch decide whether a chord rises?

**Keep the choice experimental.** Older openings helped work 005, but hurt work 004 on the comparable opening sites. This reversal remains when the player is excluded from fitting. The 004 predictions also lose to the average replacement by a different take from the same person.

[Locked comparison](PLAN.md) · [Results](results.json) · [Script](check.py)

Use the [R025 four-class law](../../round025/opening/README.md) unchanged, conditional on compact or rising. Score all [R048 fresh binary targets](../../round048/roll/README.md) from two exposed held works. These three-key grips have at least 32 ms overlap, octave span or less, no anticipated target and no detected higher carry over the current bass. The eligible subset requires at least 450 ms to the following bass, the lowest key among the earliest simultaneous attacks, and one or more older observations. Rechecking co-attacks against MIDI includes one earliest tie in each eligible subset. Hand assignment is inferred and schedule legality is untested.

## Prediction

Log loss in nats, equally weighted by musician, take and observation. Recent uses its own fit on positions 1–4 back. Hidden runs the long fit with only those observations. Long also uses positions 5–16 back. The two replacement columns keep the latest four and report average loss over all four alternative takes or six other musicians on the same take number.

| Work and subset | Rising / total | Recent | Hidden | Long | Other take | Other musician |
|---|---:|---:|---:|---:|---:|---:|
| 004 all | 92 / 318 | .4933 | .4912 | .4976 | .4900 | .5120 |
| 005 all | 112 / 377 | .5129 | .4961 | .4633 | .4829 | .5250 |
| 004 eligible | 28 / 48 | .6289 | .6833 | .6873 | .6642 | .6928 |
| 005 eligible | 57 / 103 | .5759 | .5921 | .4780 | .5531 | .6327 |

* On 004 eligible, long improves loss over recent on 2/6 musicians. Brier worsens from .2200 to .2474. Excluding each musician from training gives .6920 recent and .7183 long. On 005, 6/7 improve, Brier drops from .1973 to .1603 and exclusion gives .6667 versus .4988.
* Requiring lowest first favors rising by construction. Dropping only that condition still gives .4739 versus .4857 on 004 and .5003 versus .4249 on 005. Requiring the proposed R025 equal rise to fit before 240 ms with 55 ms of common sustain retains 48 and 101 sites. Restricting the older presence test to fresh binary observations retains 40 and 85. Both checks preserve the reversal.
* The estimated chance of a different draw when older observations are hidden is 12.7% and 10.6% on eligible targets. This is the absolute probability difference under one shared uniform variate. No player changes or realized gestures were tested.

## Which older attacks count?

Primary history retains all four R048 opening classes, including new attacks over a held earlier note, starting at or after their own bass and within a contiguous measured window. The [R025 runtime](../../round025/opening/execute25.py) observes post-bass contacts. R048’s extraction starts 60 ms earlier, so filtering that inventory can omit groups that would emerge by counting only post-bass contacts from scratch.

The archival replay trusts all earlier R048 openings within 16 positions, even across missing cells or where the first attack anticipates the bass. It reproduces the parallel fit's R025 losses of .45261 and .42052 overall, and .75808 and .53729 on its 40 and 85 sites. As a follow-up, removing anticipations alone shifts overall loss to .50026 and .44873. Enforcing continuity alone gives .46707 and .44772. On the primary eligible subset even the archival replay loses narrowly on 004 to its own recent fit (.65281 versus .65114). These controls limit claims about an individual player's particular performance.

Run `.venv/bin/python -IB pretrain/round054/transfer/check.py` with the earlier local inputs. The script verifies the original model and performs the original leave-one-musician-out training on works 001–003 only. See [credits](../../../player/SOURCES.md) and [ACoRD terms](../../../player/ACoRD-LICENSE.txt). Numeric predictions stay local.
