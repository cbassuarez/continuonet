# R052 · The timing of a roll the player already chose

[Ordinary player](http://127.0.0.1:8801/labs/continuonet/) · [Plan](PLAN.md) · [Earlier timed rolls](../round049/README.md) · [Transfer](transfer/README.md) · [Checks](receipt.json)

**On 24 new bass lines the model changed five of 96 harpsichord readings.** Every changed group already rose from its lowest to its highest note. The first contact, pitches, fingers, releases, bass and clock stayed fixed. The two later contacts came closer as a group to the distribution measured in both held works. All 24 organ readings stayed the same.

## Listen

[One concealed A/B comparison in 4.52 seconds](../../local/round052/review-AB.wav). Which spread settles more naturally into the following bass? A tie or neither is useful. The [review preparation](review.py) checks the original evidence, preserves the randomized order and leaves the decision to a listener.

[Three labeled comparisons in 18.26 seconds](../../local/round052/continuonet-ordinary-rolls.wav). The earlier player goes first in each pair. The native and worker calls use precisely the same ordinary score, practice and seed without a stroke request.

| Later reading starts | R051 | R052 | Change |
|---|---|---|---|
| 2.34 s | [F major](http://127.0.0.1:8801/listen/source-r052-opening) | [523691](http://127.0.0.1:8801/listen/return-r052-opening) | Top key arrives 90 ms later. The next bass still enters on time. |
| 8.08 s | [D minor](http://127.0.0.1:8801/listen/source-r052-inner) | [523949](http://127.0.0.1:8801/listen/return-r052-inner) | Over C the middle key moves by 4 ms and the top by 69 ms. |
| 15.03 s | [C minor](http://127.0.0.1:8801/listen/source-r052-minor) | [524433](http://127.0.0.1:8801/listen/return-r052-minor) | The top of the E♭ chord arrives 47 ms later. Hear both A♭–G arrivals in the full take. |

## Where the change is allowed

The [ordinary reader](build.py) uses one [timing decision](roll52.py) on a verified plan. It looks for the first ascending grip of three fresh keys with no ties lasting at least 450 ms. Three measured upper keys must already rise, with gaps of at least 8 ms and a span of at least 48 ms. The protected cadence, earlier commitment, carried notes, projected edits, previews, ornament-off jobs and a winning memory decision all take precedence. Existing explicit requests keep their previous semantics.

The original R049 law draws one pair of intervals from twelve timing cells fitted on 283 rises in three ACoRD works. No weights were refit. Any change to measured activity, the non-target fingers, a voice, a release, a required hold or the projected hand cancels the offer. A shift of less than 35 ms on both notes also leaves the current timing alone. There is no search for a more conspicuous draw. The actual hand can have a different posture 120 ms into the new roll. This is recorded on the cut.

## Evidence

On the [304 familiar requests](screen.json) the 28 eligible rises supplied 25 first offers. The [300 timing tests](cells.json) cover each timing cell at each first offer, counting every refusal at its original timing. The [ordinary calls](actual.json) retimed nine of 304 jobs exactly as predicted. On the [fresh lines](transfer/README.md), the player produced 66 ascending groups, of which just six in five jobs passed the placement and contact checks. Every first offer on those five jobs played.

Two-gap energy score in ms, lower is closer to the performance distribution.

| Panel | Work 004 before | After | Work 005 before | After |
|---|---:|---:|---:|---:|
| Familiar, weighting the twelve possible timings | 24.55 | 22.33 | 25.50 | 23.09 |
| Familiar, ordinary draws | 24.55 | 22.38 | 25.50 | 22.84 |
| Fresh, ordinary draws | 31.64 | 25.43 | 32.85 | 24.06 |

These scores compare distributions on groups already rising. They cannot establish when a roll is appropriate, or whether listeners prefer the result. The five fresh cases span four designs. The first model and the target set use the same keyboard practice corpus. Works 004 and 005 were held out of the timing fit and have been used in previous evaluations.

* The old regression suite initially stopped at an expected MIDI difference. The [new check](regression.py) keeps the original MIDI requirements on the verified source of any automatic change, then [compares both played results](actual.py). All 397 jobs played, 26 with changed timing. The 405 earlier direct and adapter checks remained exact. All 39 explicit controls in the transfer audit retained R051 behavior.
* In the [six longer memory comparisons](returns.json) three of 44 segments received new timings. Their reference MIDI and hand tokens were recovered exactly, and all six pairs retained the original response to the earlier gesture. Muting that cue still removes the difference.
* The [stream tests](guard/README.md) used seven real R051 tokens and checked 50 malformed inputs. The Boolean ordinal from R051 is now rejected even on an edited or nonordinary call. In one roll a key crosses the 120 ms posture sample. The returned hand then records two keys at the sample time, and the final hand after the next job agrees.
* The original site worker, sampler and score verified the three pairs. All 36 figure checks and 292 listening addresses passed. The site and released model have not been changed.

## Reproduce

Follow the [local instructions](../../dev/README.md) through R051. Keep R051 on port 8800 and the release on 8765 for browser comparisons. The [guard](guard/README.md) and [transfer](transfer/README.md) reports explain their independent checks.

~~~sh
D=pretrain/round052
Y=.venv/bin/python
before=local/round051/player-1a7ca55fea43
mkdir -p local/round052
"$Y" -IB "$D/screen.py" "$before"
"$Y" -IB "$D/gaps.py" "$before"
"$Y" -IB "$D/gaps.py"
p=$("$Y" -IB "$D/build.py")
for script in regression accepted returns actual auditions; do "$Y" -IB "$D/$script.py" "$p"; done
node pretrain/round024/pack.mjs "$p"
node "$D/links.mjs" "$p"
"$Y" -B dev/check_server.py "$p"
"$Y" -B dev/serve.py --whole --port 8801 --player "$p" --takes local/round052/links.json
~~~

Then in another terminal use the site's existing Chrome dependencies.

~~~sh
D=pretrain/round052
node "$D/worker.mjs" 8801 "$D" 8800
node "$D/routes.mjs" 8801
node --input-type=module -e 'await import("./pretrain/round030/listen/route.mjs");process.exit(0)' route 8801 "$D"
node "$D/excerpts.mjs" 8801
node dev/check-figures.mjs 8801 8765
.venv/bin/python -IB "$D/receipt.py"
~~~
