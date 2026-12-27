# ContinuoNet R025

[Open the local instrument](http://127.0.0.1:8774/labs/continuonet/) · [Verification](receipt.json) · [R024 comparison](../round024/README.md) · [Plan](PLAN.md)

**The ordinary player can now leave a finger free for a fast half cadence.** On the most revealing return study, remembering activity eight bass attacks earlier also changes a single right-hand strike into seven. The return study is opt-in. The same guarded reader serves the ordinary score, experimental requests, Python and the browser. The public player and site are unchanged.

## Listen

The [66 saved performances](takes.json) use the site's normal sharing and notation. Editing a score generates a fresh reading with ordinary settings. R024's [listening repertoire](../round024/README.md#listen) remains available on 8773 and under the same names on 8774. These are selected demonstrations. No listener result is recorded.

| Compare | What reaches the keyboard |
|---|---|
| [Earlier cue hidden](http://127.0.0.1:8774/listen/return-8-hidden) · [Cue heard](http://127.0.0.1:8774/listen/return-8-full) | **9.43 s**, second time through. The right hand plays one A or seven notes around A. The same player, first statement, intervening actions, grips, fingers up to this point, clock and entire left hand. |
| [Reattack](http://127.0.0.1:8774/listen/fast-major-strike) · [Hold to V](http://127.0.0.1:8774/listen/fast-major-hold) · [Reattack before v](http://127.0.0.1:8774/listen/fast-minor-strike) · [Hold to v](http://127.0.0.1:8774/listen/fast-minor-hold) | **6.15 s**, G in the bass after A♭. G above it stays down. F moves to D and C falls to B♮ or B♭. The primary tonus stays C minor. Preparation and ornament change together. |
| [Hidden](http://127.0.0.1:8774/listen/return-answer-hidden) · [Heard](http://127.0.0.1:8774/listen/return-answer-full) | At 16.03 s, five attacks become nine. The earlier cue is eight bass events away. |
| [16 hidden](http://127.0.0.1:8774/listen/return-16-hidden) · [16 heard](http://127.0.0.1:8774/listen/return-16-full) | At 17.87 s a compact entry gains a fourth attack. It ends within 130 ms. The nearer eight-event cue is active too. This case cannot distinguish which delay predicts better. |
| [Dotted](http://127.0.0.1:8774/listen/pulse-dotted) · [Even](http://127.0.0.1:8774/listen/pulse-even) · [Three attacks](http://127.0.0.1:8774/listen/pulse-three) | The upper C first enters at 563, 375 or 750 ms. In the last reading the middle key waits until 563 ms. Clock, grips, registration and bass hand agree. These are specific pulse exercises. |
| [Original](http://127.0.0.1:8774/listen/opening-original) · [Rising](http://127.0.0.1:8774/listen/opening-up) | In the first chord the three upper attacks go from a compact group to a rising spread of about 125 ms. There is no prior history at the start. |
| [3.12](http://127.0.0.1:8774/listen/study312) · [Suspension](http://127.0.0.1:8774/listen/suspension) · [Rising around a held note](http://127.0.0.1:8774/listen/held-up) · [Pincé](http://127.0.0.1:8774/listen/bass-pince) | Earlier controls for the short sixth, resolution, held-key reorganization and bass clarity. |

## Ordinary playing

A remaining terminal 763 fault can trigger one further offer, only when the original refusal was “Earlier fingers required.” A moving structural support may leave enough time for its next pitch. If a silent finger exchange was already completed, preserve its original release exactly. Never shorten a prepared, bound, ornamental or retained key. All ordinary checks still apply and the earlier releases, fingers, transfers, bass hand, tempo map and register must match. Failure returns the original performance. The original option for comparison is `anticipate=False`. This intervention knows no special seed, key, school or test score.

| Exercises | Before | R025 | Additional holds | Unchanged earlier and left-hand assignments in repairs |
|---|---:|---:|---:|---:|
| Fast 2/4, development | 89/96 | 96/96 | 7 | 178 |
| Later targeted 2/4 | 162/192 | 184/192 | 22 | 493 |

[Development](anticipate/README.md) · [Stress designs and readback](stress/README.md) · [Integrated checks](checks.json). The first 168 additional requests had no repair opportunities. The later panel used 24 original bass contours. Eleven repairs followed three different preparations. All repairs used seed 25636. All eight remaining misses would change an earlier attack. Four occur at other seeds. All the scores played. A correct third and playable score alone do not guarantee the intended voice leading. The measured gain supports a guarded mechanical option, with no evidence yet for a general rate across fresh draws.

## Training and decisions

* [Returning activity](returns/README.md) uses 3,887 aligned pairs from five works, with 2,688 in fitting. The earlier cue reduces log loss against four recent flags on both held works. Matched alternate performances weaken the attribution to this specific take. In 64 player requests, 239 opportunities yielded 12 changed readings. With a common clock, eight preserved the prefix and bass hand and four were rejected. Only one accepted intervention switched the central activity measure. A visible request now automatically computes its hidden control under the same lock and uses that control on failure. This extra cost applies only to the intervention.
* [Opening three keys](opening/README.md) uses 5,706 observed groups. Long history improves held prediction. The player changed five readings but did so equally with recent history. The [dyads](pairs/README.md) show why sustained inner keys have to be separated from earlier releases. Only three of 111 held-out inner holds had a rising pair. Keep automatic sweeps around them off.
* [Dance and meter](dances/README.md) screens 4,530 bars in 53 movement groups. Previous-bar activity helps predict density and renewal against meter alone, with mixed evidence for the exact temporal order. None of twelve title-specific decisions passed. The [original 352 readings](ensemble_initial.json) had only one named-source spread and no matched trio. [Offering earlier](EARLY.md) allows a free long harmony to take the place of a line before either is played. In the [rerun](ensemble.json) five of 64 prior-bar comparisons changed right-hand attacks. In [24 further matched sets](early.json), six had three distinct opening schedules with the same opening pitches, registration and full bass. The pinned example uses distributions from BuxWV 159 and BWV 582 in 3/4 and BWV 1031 in 6/8 with the same quarter period. This mapping from upper-staff timing to the fingers is editorial. No automatic dance classifier or general ornament boost at half closes passed.
* [Unchanged controls](parity/parity.md) include 185 direct MIDI and ledger comparisons and 220 bridge responses. Four first draws declined and played at the same later seeds as before. The [worker](worker.json) regenerated all ten new cadence and return readings from score and seed. The [audio checks](sound.json) measured 28 contrasts with the site's sampler. The ordinary and debug pages agree, and all 36 buttons played. No production deployment, physical keyboard trial or preference test was undertaken.

## Use the same reader

Use the project interpreter from the unpacked player directory. Event positions are zero-based. The archive preserves the existing R024 evidence key so all earlier ledger consumers continue to work. The model field identifies R025.

~~~python
import reader

cfg = dict(text="C3 D3 E3 F3 | E3 D3 C3 D3", key="C", meter="2/2",
           bpm=68, passes=3, finish="C3*4", instrument="harpsichord",
           school="continuo", seed=25133)
a = reader.chains(**cfg, repeat=dict(event=11, lag=8, hide=True))
b = reader.chains(**cfg, repeat=dict(event=11, lag=8))
proof = b["round024"]["echo25"]["comparison"]
assert proof["passed"] and proof["changed_attacks"]
assert reader.verified25(a) != reader.verified25(b)
ledger = reader.performance(b)
~~~

Use `repeat=dict(trace=True)` to inspect eligible entries. `opening=dict(mode="long")` requests a three-key decision and `upper="context"` tests completed-bar feedback. Use these separately for attribution. The experimental controls are independent of UI configuration. For the frozen clocks and left-hand controls reproduce [auditions.py](auditions.py). The [source credits](../../player/SOURCES.md), [ACoRD terms](../../player/ACoRD-LICENSE.txt) and source ledgers in the individual studies apply.

## Verification

Recreate [the R024 archive and original validation ledgers](../round024/README.md#verification) first. The build pins its complete parent archive. Subsequent calls operate on a single extracted player. The historical initial panel predates the early offer and is retained as a separate measurement. Scripts compare against the actual final archive.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round025
player=$(.venv/bin/python -IB "$D/build.py")
for test in parity/check check opening/panel ensemble early auditions
do
  .venv/bin/python -IB "$D/$test.py" "$player" || exit 1
done
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py player local/round024/player-5ac06f1b0ab5 "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8774 \
  --takes "local/round025/takes-$(basename "$player")/links.json"
~~~

In a second terminal with the site's browser test dependencies installed, run the tests and reconcile the archive, MIDI, saved notes, Web Audio and observed page state.

~~~sh
D=pretrain/round025
node pretrain/round024/sound.mjs 8774 "$D"
node dev/check.mjs 8774
node dev/check-play.mjs 8774
node dev/check-figures.mjs 8774
node "$D/worker.mjs" 8774
node dev/check.mjs 8774 --plain
.venv/bin/python -IB "$D/receipt.py" local/round025/player-1acd560c21ab
~~~
