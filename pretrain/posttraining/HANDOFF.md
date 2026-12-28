# ContinuoNet gesture post-training · pre-release handoff

**Keep the main reader and weights unchanged.** No deployment step, port, new model, UI hook or training data is required. R158 2efcd9a4511e supplied the controlled comparison. R161 b1cf39b7f205 on 8844 passed a separate compatibility check. Results below describe original synthetic keyboard exercises, with no human judgments.

## Evidence to carry forward

The intervention let two free keys change within one long tonic, keeping attack times, lifts, group sizes, hand obligations and the next harmony fixed. A learned 25-weight scorer could keep the original or try up to two alternatives. A student-guided second fit was compared with the same amount of teaching guided by the native reader and an explicit balance rule. Each treatment had 66 offline trial slots across 48 fresh readings from 24 families. Reject changes that break the issued schedule, hand, exit, repetition or support checks.

| Saving over R158 | Original choices | With extra paired changes |
| --- | ---: | ---: |
| Student, weak-third time in room | 1,725 ms | 1,025 ms |
| Fixed rule, weak-third time in room | 1,850 ms | 1,575 ms |
| Student, weak-fifth time in room | 2,800 ms | 5,475 ms |

The third was weak when at least 12 dB below both root and fifth. Six displaced deliveries lost 650 ms, one replacement gained 350 ms and three newly changed readings lost 400 ms. The net difference was −14.58 ms per request, family bootstrap interval −59.38 to 17.71 ms. The independent full-mix check with the third omitted changed by −0.148 dB on average, interval −0.963 to 0.490. The wider student and projection-guided continuation played identical schedules. Refreshing the guide in six additional training-only rotations yielded five ties and one loss on third support.

All 16 fits, 450 labels and 48 replays were checked. R161 reproduced the 64 original initial training requests and 197 forced alternatives, including all 65 admissions and all vetoes. This tests compatibility on long tonic renewals, without a new room run on R161. No conclusion about moving sections, other readers or listener preference follows.

## Human feedback before any final fit

Reserve complete works for confirmation before showing variants. Group related excerpts, keys, tempi, seeds and overlapping windows. Record checkpoint, score and settings, seed, heard take or event digest, playback completion, start and stop ticks, surrounding context, scope, response, stable decision ID and permissible use. Keep presentation order separate from model identity. Never reveal held answers to the fit.

| Scope | Audible comparison | Where a usable preference belongs |
| --- | --- | --- |
| Measure | Same lead and exit, one change to an issued rhythm, grip or renewal. | The responsible proposal or short plan within that measure. |
| Transition | Begin before the prior release, include the arrival and next supported grip. | The joined hand movement, preserving transfers, due releases and directed voices. |
| Ending | Include the approach, arrival and audible release. Separate internal arrivals from final closes. | A single cadence plan including its release. Keep departure checks for internal arrivals. |

**First option for sparse feedback.** Keep single-take comments localized. Reproduce the actual objection, propose one legal alternative and check the change survives rendering. Distinguish explicit rejection, tie, neither, unsure and incomplete playback. Use a confirmed hard fault as a regression check. An objection alone supplies no preferred alternative.

**Fit option for matched decisions.** For a decisive pair of distinct legal performances, fit one small regularized adjustment to the existing decision score, anchored to the pre-release weights. Use one comparison per judged window, balance by work and prevent overlapping votes from multiplying credit. Keep scope-specific features and give an unrelated decision zero adjustment. Use only information available before commitment. Leave ambiguous multi-change judgments at passage level. Keep mechanical labels and listener preferences separate.

Compare with the untouched pre-release reader and a simple rule on held works. Require an audible change, replicated preference on independent families and no added physical, timing, support, repetition, level or style failures. Retain the pre-release weights when attribution or replication is missing. The same reader should reproduce the change through ordinary Play. No automatic promotion.

## Reproduction

Run `python3 -IB verify_posttraining.py` beside this file for aggregate arithmetic. With the local archive, pass `--archive /absolute/path/to/local/posttraining` for the sealed source and result checks. The archive contains `REPLAY.md`, `gesture-rsi-15/DECISION.md`, `rotation-158/rotate.py`, `reader-transfer-161/probe.py` and `integrity.py`. Use the project venv and one thread for reader and fit replay. The standalone check does not reconstruct private runs. Keep the archive, weights, judgments, seeds, recordings and traces out of the release.
