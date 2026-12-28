# R162 · Timing at a turn

A change of direction helped predict a small part of the unevenness between two quick attacks. It gives little reason to change a whole passage. **Keep the timing study offline.** The direction of the main result held up, while player uncertainty was wide, strict agreement gave a mixed magnitude, and successive skips in the same direction sometimes got worse.

## Question and evidence

[Plan](PLAN.md) · [Measurement](measure162.py) · [Movement features](shape162.py) · [Selection](fit162.py) · [Frozen comparison](LOCK.md) · [Test](check162.py)

This is a new question on the licensed local [V15 source list](../round061/sound/sources.json), with [recording references](../round061/sound/references.json), [R063 exclusions](../round063/pace/integrity.json) and unchanged onset estimators. The initial 689 harpsichord entries give 572 distinct recording digests assigned by credited player. The private references, player outputs and named excluded works are absent. No audio, melodic sequences or individual attack timelines are exported. Local aggregates store cross-products by recording and screen. The files here list source and aggregate digests and numerical error statistics. No weights were packaged. The recordings retain their individual licenses and credits.

Both clocks must locate six or more consecutive attacks within 18 ms of each other. Use successive gaps of 48–205 ms on the broadband clock and 38–225 ms on the harmonic clock. For an internal attack the target is the log of the time out divided by the time in. The pitch plan supplies two movements of 1–9 semitones inside a total octave. Neither measured interval is a predictor. Require pitch agreement at two or more of those three attacks. The principal transfer question admits two skips of at least three semitones. Dropping or missing intervening attacks changes membership. The detectors neither separate hands nor prove that a cell was itself an arpeggio.

| Split | Credited players | Recordings screened | Main cells | Pairs of skips | With another pair in that run |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Fitting](fit-inputs.json) | 3 | 275 | 6,183 | 1,581 | 1,073 |
| [Other Magnatune](magna-inputs.json) | 6 | 197 | 3,521 | 1,030 | 721 |
| [Other archive](archive-inputs.json) | 8 | 100 | 3,096 | 793 | 550 |

Loss is mean squared log-ratio error, with equal recordings within player, then equal players. Within a run use the exact expectation over permutations of interval pairs between eligible places. For a lone observation this control is identical. In [development](development.json), leaving out one player at a time favored ridge .05 on all main cells with five terms. They describe a constant offset, difference in travel, changing direction, a peak and returning exactly to the first key. The training-fold improvement was limited to two players of three.

## Transfer

For each row the numbers give the two clock errors at equal time and with the frozen estimate. A positive gain favors the estimate. The permutation column gives the benefit of correct placement relative to a shuffle, averaged across clocks.

| Group | Equal | Estimate | Gain over shuffle | Players gaining against equal |
| --- | --- | --- | ---: | ---: |
| [Magnatune](magna-checks.json) | .155192 / .178527 | .152169 / .175728 | .001477 | 5/6 |
| [Archive](archive-checks.json) | .205657 / .275483 | .204584 / .270286 | .000312 | 5/8 |

The registered checks against equal, bias and shuffle passed on both clocks for both weight precisions. Travel alone was weaker in both. When only the players with at least 20 pairs count, 5/6 and 4/5 gain. Removing the named overlap in composer credits leaves 614 and 432 pairs. Gains remain positive on both clocks. Simple player resampling gives descriptive 95% ranges of −.000773 to .006136 and −.003608 to .009274 against equal, both including zero. Work, ensemble and recording context can still matter.

Pairs continuing in the same direction lose .001112 and .000868 in the Magnatune comparison. Archive turn-only placement is slightly worse than shuffling within turns. With unanimous pitch agreement, the archive gain against equal falls to .000230 and .000400. Estimated RMS displacement in a nominal 180 ms span is about 1.8 ms by local linearization. Calculating the split exactly over all legal skip pairs gives −1.482 to +3.750 ms relative to the midpoint. Signed byte storage changes it by at most .032 ms. Neither log-ratio error nor those shifts measure listening preference, intended accent, inégales or direction of a strum.

Run `.venv/bin/python -IB pretrain/round162/verify162.py` with the local sufficient statistics. It compares an artificial motion against direct error and all 24 target permutations, checks the two-stage split and replays the full selection and transfer. To recover aggregates from the retained source cache run `measure162.py` under the same interpreter with each of `fit 2`, `magna 2`, `archive 1`, then `fit162.py` and `check162.py`. Do not use another fit on these same player comparisons as independent confirmation.
