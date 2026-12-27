# ContinuoNet R037 · After the third has sounded

[Listen locally](http://127.0.0.1:8786/labs/continuonet/) · [R036 player](../round036/README.md) · [Plan](PLAN.md) · [Measurements](results.json) · [Verification](receipt.json)

The earlier fingering in R036 fixed 76 arrivals, but each became a single statement of two notes against the held key. **The upper hand often has room for a turn after establishing the third.** In 42 of those 76 cases, an adjacent finger could play the neighbor with every unrelated strike, release and finger fixed. Whether to do that in performance remains open. This is a listening study on the same R036 archive. Edits and ordinary Play still use the ordinary reader.

## Listen

Start with the harpsichord. Play the first two links to **6.43 seconds**. In the first, the B stays put over E minor. In the second, B dips to A and returns while E and G remain down. Every other contact and every later chord are identical. The third link starts moving earlier and climbs as far as E before stepping down. Its later music changes too.

| Local arrival | R036 | Isolated neighbor | Native ornamental line |
|---|---|---|---|
| Harpsichord, E minor at 6.04 s | [Plain](http://127.0.0.1:8786/listen/answer-harpsichord-25-still) | [B–A–B](http://127.0.0.1:8786/listen/answer-harpsichord-25-turn) | [Seven attacks](http://127.0.0.1:8786/listen/answer-harpsichord-25-moving) |
| Organ, E major at 4.22 s | [Plain](http://127.0.0.1:8786/listen/answer-organ-88-still) | [G♯–A–G♯](http://127.0.0.1:8786/listen/answer-organ-88-turn) | [Division on the fifth](http://127.0.0.1:8786/listen/answer-organ-88-moving) |
| Organ, C minor at 11.83 s | [Plain](http://127.0.0.1:8786/listen/answer-organ-19-still) | [G–F–G](http://127.0.0.1:8786/listen/answer-organ-19-turn) | [Movement on E♭](http://127.0.0.1:8786/listen/answer-organ-19-moving) |
| Organ, C minor at 3.90 s | [Plain](http://127.0.0.1:8786/listen/answer-organ-41-still) | Existing commitment | [Upper turn and descent](http://127.0.0.1:8786/listen/answer-organ-41-moving) |

The earlier [A♭–G major](http://127.0.0.1:8786/listen/ground-ordered-major-after) and [A♭–G minor](http://127.0.0.1:8786/listen/ground-ordered-minor-after) controls remain available. All 162 links use the standard staff and sampler.

## Why the motion disappeared

The repeated-ground reservation assigns the common pitch to a finger through the bass change. In the R036 player, `play.project_slot` passes a quiet instruction for the whole grip when any tone is carried. The upper decision in `voice14.arrange` therefore returns before proposing a line. This explains why assigning higher probabilities to ornamental families alone would leave these arrivals plain. [Paired attack counts](../round036/activity/README.md)

### Let the existing learner propose

[Invite one proposal](invite.py) by letting the usual upper arranger consider a line at one reserved arrival. Keep the chord constructor and the remaining safety checks. Runs are independent with one invitation per performance, using the same exercise, timing controls, seed, instrument and practice as the R036 result. The tests use the known positions of repaired joins. They do not predict where a player should decorate a new ground.

* Of 76 targets in 45 requests, 21 are protected near the ending. Four of those are also omitted. The arranger receives an invitation at 55. A nonbasic proposal appears during search at 39. In 24 a line or additional strokes remain at the chosen slot after the reader finishes.
* Only **four** meet the independent comparison against R036. Of the 24 moving readings, 20 changed commitments and 13 missed the early probe. Reasons overlap. Three acceptable examples use organ and one harpsichord. Both correct moving pitches sound at the early probe in every accepted example. The first nonchord pitch enters later.
* All four change subsequent attacks or releases. Listen through the following bass to hear the consequence. [Schedules](takes.json) · [Sampler](sound.json)

### Hold the rest of the phrase still

The [isolated experiment](settled/README.md) instead inserts one adjacent note after the third and fifth have sounded together. The original principal comes back on its original finger and lifts at its original time. The procedure tests 236 routes and keeps 85 mechanical witnesses across 46 positions. Requiring adjacent fingers in pitch order leaves 72 witnesses across **42 positions**. This extra test is exploratory. It does not establish comfort at a physical keyboard. Seventeen positions were already committed to other activity. The three isolated listening examples are the intersection with the native experiment, and all three pass the stricter finger test.

These saved edits have their own [verification and timing records](isolated/takes.json). They were made on the verified schedules and checked again through the finger and harmony validators. They are editorial illustrations. The four longer lines come from the existing trained proposal and timing models under an experimental invitation. Neither count estimates a historical rate. The [written evidence](evidence/README.md) has no matching held-root half cadences. No additional weight was fitted to make a half cadence more florid than a tonic.

## Reproduce

First reproduce the [R036 reader and activity panel](../round036/README.md#reproduce), keeping port 8785 available. The coverage audit also needs the private [contrast ledgers](../specials/divisions/contrast/README.md). Run from the repository root.

~~~sh
D=pretrain/round037
.venv/bin/python -IB "$D/evidence/coverage.py"
.venv/bin/python -IB "$D/invite.py"
.venv/bin/python -IB "$D/settled/check.py"
.venv/bin/python -IB "$D/settled/directions.py"
.venv/bin/python -IB "$D/auditions.py"
.venv/bin/python -IB "$D/isolated/auditions.py"
.venv/bin/python -IB "$D/check.py" --pack
node pretrain/round028/sound.mjs 8785 "$D"
node pretrain/round028/sound.mjs 8785 "$D/isolated"
.venv/bin/python -B dev/serve.py --whole --port 8786 --player local/round036/player-cda27cae649a \
  --takes local/round037/links.json
~~~

Run `node pretrain/round037/routes.mjs` and `.venv/bin/python -IB pretrain/round037/check.py` in a second terminal. The first browser attempt timed out seeking written position 13 in a repeated seven-position score. The measurement now follows the performance position and checks the corresponding written position and active keys at the same instant.
