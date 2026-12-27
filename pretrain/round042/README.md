# R042 · What happens when the bass comes back?

[Player](http://127.0.0.1:8791/labs/continuonet/) · [24.56-second recording](../../local/round042/continuonet-memory.wav) · [Plan](PLAN.md) · [Results](results.json) · [Verification](receipt.json)

**An earlier gesture can change the returning figure with no instruction at the return.** On the independent panel of 96 streamed returns it changed none. The observed effect is rare. This is a development checkpoint.

## Listen

The clips start one bass before the decision. Each pair plays A followed by B at equal gain. The complete links include the source and every intervening key. Press Play. The first pair compares two models on the same seed. The other pairs run R042 on both sides. In those three the experimental instruction changes only the opening stroke. There is no instruction to recall anything, no selected lag or target, and no new setting in the interface.

| First and second target in the recording | Complete takes | Listen for |
|---|---|---|
| 0.81 and 3.51 s | [R041](http://127.0.0.1:8791/listen/plain-r042-steps) · [R042](http://127.0.0.1:8791/listen/return-r042-steps) | A4 becomes A–B–A–B–A–G–A at 9.43 s. The last four observations do not produce it. Keeping rhythm and timing alone does. |
| 6.74 and 9.64 s | [A](http://127.0.0.1:8791/listen/r042-8-arc-a) · [B](http://127.0.0.1:8791/listen/r042-8-arc-b) | Eight positions later, at 8.70 s, the right hand in B descends from F5 to A4. There are 27 identical intervening contacts. |
| 13.15 and 16.26 s | [A](http://127.0.0.1:8791/listen/r042-8-organ-a) · [B](http://127.0.0.1:8791/listen/r042-8-organ-b) | Eight later, at 9.92 s, the organ answers one E♭5 with six alternations of F and E♭. There are 50 intervening contacts. |
| 19.81 and 23.09 s | [A](http://127.0.0.1:8791/listen/r042-16-rise-a) · [B](http://127.0.0.1:8791/listen/r042-16-rise-b) | Sixteen later, at 18.67 s, a new F5 enters above C in B. There are 85 intervening contacts. |

The [browser worker and sampler](sound.json) reproduced the native requests, schedules and carried hand digests. The [ordinary page](route.json) displayed and scheduled all eight through the decision. The recording isolates the last two bass positions of each comparison so the earlier stroke cannot bleed into the target through an acoustic tail. It uses the site's 5 ms decoder, active keyboard samples, a channel-wise median of three renders, a common level and short fades. The [renderer](listen.mjs) checks the preceding signal and the contrast during the target. This is signal evidence. There has been no listener judgment.

## How the decision works

[Integration](build.py) · [Decision and verification](memory42.py) · [Signed weights](../round027/precision/README.md)

The original gate retains its three noisy scores for free, plain and ornament. Following the native solve, the player reads the actual closed intervals, and for a stream it uses only kept keys. A rest or divided harmony breaks the history. At an interior free position the written bass, spelling, local position, duration, figure, meter, beat, signature, harmonic role and required pitch classes must recur exactly at eight or sixteen. When both match the label is sixteen. The network sees every contiguous observation up to sixteen. It does not take that label as input.

This reuses 432 coefficients trained on 5,712 measured opportunities. No retraining or gain multiplier. The score moves half its value away from plain and half toward ornament, or in the opposite direction for negative scores. The candidate selection uses the same draw. The player spends at most two additional solves and accepts at most one change per call. Later opportunities in the audit describe the first plan. They are never substituted for observations of the final playing.

The replay anchors bass lifts, clock and protected gestures in the solver. Acceptance requires a changed sequence of upper pitches in the retained target. The earlier keys and fingers, entire lower hand, protected approaches and arrivals, appended finish, registration, written plan and outgoing obligations must match. Later unprotected playing may develop differently. A lost draw, ambiguity about a completed hand or musical disagreement restores the verified original. Explicit studies and projected edits retain their own checks. [Guard cases](guard/README.md) exposed malformed histories and an appended ending which reused cycle zero. The final build rejects inconsistent written rhythms and distinguishes the last local reset from the last statement.

## How often?

The [complete panel](panel.py) has six original lines with 48 realizations each. All **288/288** requests played on both versions, covering 6,432 bass positions and 39,173 delivered contacts. 157 scores supplied 221 eligible returns, 98 at eight and 123 at sixteen. The [controlled replays](controls.py) used identical original scores and draws, then passed every prospective switch through the full solver.

| Earlier information in the recurrent contribution | Different sampled winners | Different performances |
|---|---:|---:|
| Full | 16 | 1 |
| Four recent observations | 2 | 0 |
| Written rhythm and performed timing | 5 | 0 |
| Activity muted before the last four | 8 | 1 |
| Activity muted just at the matching position | 14 | 1 |

Ten full proposals changed protected keys, one changed fingers and four lost the chosen entry in a retry. At 420445 the audible order changed but the same five pitches and activity survived. Muting the matching bit reproduced the change. **No new ornament attributable to that one bit was established in these 288 readings.** The [independent transfer](transfer/README.md) includes 96 two-job streams. All 192 calls kept the earlier schedule, assignments and carried state. 160 scored returns produced one different draw, then identical pitches. All 117 written debts resolved.

The [measured-performance reanalysis](power/README.md) found lower loss with longer history on both held works. Muting the eight-back flag improved aggregate prediction at eligible spans on both. Neither work contains an exact eligible return. The predictor concerns central upper attacks and is undercalibrated. There is no general historical conclusion about repeating a particular flourish.

## Causal controls and search cost

[Earlier controls](probe.py) · [512 additional draws](EXTENSION.md) · [Two further blocks](EXTENDED.md) · [All counts and switches](results.json)

Two of the six earlier R030 positive pairs retained a distinct target pitch in ordinary playing. Both were eight back. R030 carried sixteen plus one recent interval in its longer probe. The new window uses exactly sixteen, and the old long examples made the same choice on both sides. On one previously exposed line with new target seeds the following counts include every draw. These are repeated draws on the same music.

| Target seeds | Scored | Different winners | Different attack order or content | Different pitch set |
|---|---:|---:|---:|---:|
| 426000–426511 | 249 | 2 | 0 | 0 |
| 426512–427535 | 495 | 13 | 5 | 3 |
| 427536–428559 | 500 | 6 | 0 | 0 |

The first block included one changed protected key at 426094 and one unchanged pitch sequence at 426473. The latter was omitted from the short motivation for the supplement. All results appear above. On these jobs the two source histories differ at one activity bit only. The [screen](sixteen.py) runs the common physical solve once per draw, computes both prospective winners and replays both requests for each disagreement. Muting the cue, muting older activity, retaining only four observations and keeping only timing all eliminated each delivered contrast. The first new pitch contrast, 427025, is in the recording. The other two are 427123 and 427249. No preference, calibrated probability or new work count follows.

## Cadences and regressions

Of 192 retained-seventh approaches, the same 19 failed in both players across 12 jobs. The [diagnostic](faults.json) asked for the identical score with a fresh continuation. The existing join planner solved all twelve but changed every clock and lower hand and ten earlier finger records. Those solutions could not replace an already committed performance. This difference needs a common planning decision before the first attack.

All [66 earlier stream tests](continuity.json) kept the prior 5,223 contacts. The [same delivered seeds](accepted.json) agree on 185 direct and 220 bridge readings. The [retry comparison](parity.json) still differs at 71302. The old R025 cancellation check assumed that an ordinary call equals hidden memory. [Seed 25133](guard/9dbbd899f0ff-legacy.json) now deliberately differs there. The [updated test](regression.py) checks the actual change before and after interruption and repeats the former comparison with the ordinary correction zeroed. [All 397 prior panel calls](checks.json) passed.

## Reproduce

Use the locally sealed R041 archive, Python 3.14 with NumPy, the sibling site and the cached WebAssembly runtime described in [the local setup](../../dev/README.md). The guard, transfer and power directories each include independent commands. The two additional seed blocks use the same pinned screen as the first one.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round042
py=.venv/bin/python
player=$("$py" -IB "$D/build.py")
"$py" -IB "$D/runner.py" local/round041/player-724c04d7e33e parent
"$py" -IB "$D/runner.py" "$player" full
"$py" -IB "$D/controls.py" "$player"
"$py" -IB "$D/probe.py" "$player"
"$py" -IB "$D/sixteen.py" "$player"
"$py" -IB "$D/expand.py" "$player" 0
"$py" -IB "$D/expand.py" "$player" 1
"$py" -IB "$D/results.py" "$player"
"$py" -IB "$D/faults.py" "$player"
"$py" -IB "$D/regression.py" "$player"
"$py" -IB "$D/continuity.py"
# Expect exit 1 for the earlier retry.
"$py" -IB pretrain/round025/parity/check.py "$player"
"$py" -IB pretrain/round034/accepted.py "$player" "$D"
"$py" -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
"$py" -B dev/check_server.py "$player"
"$py" -B dev/serve.py --whole --port 8791 --player "$player" --takes local/round042/links.json
~~~

In a second terminal run

~~~sh
D=pretrain/round042
node pretrain/round028/worker.mjs 8791 "$D"
node "$D/routes.mjs" 8791
node "$D/listen.mjs" 8791
node pretrain/round030/listen/route.mjs 8791 "$D"
.venv/bin/python -IB "$D/receipt.py" local/round042/player-9dbbd899f0ff
~~~
