# ContinuoNet R036 · One chord earlier

[Play R036](http://127.0.0.1:8785/labs/continuonet/) · [Prior R034](http://127.0.0.1:8783/labs/continuonet/) · [Study](../round035/README.md) · [Plan](PLAN.md) · [Checks](receipt.json)

**The ordinary player can now prepare the hand one chord before the approach to a half cadence.** This applies to a written 763 resolving into a complete root-position 853 at the end of a repeated minor ground. The primary key stays in force and the written third determines the quality of the local fifth. The same sealed reader serves both keyboards, all four ornament practices, Python and the browser. This is a local decision about fingering and preparation. It adds no fitted weights or production UI changes.

## Listen

Start on organ. At **3.89 s**, the bass reaches C. The older take leaves C and G exposed. Its high E or E♭ enters about 850 ms later. The new take places E or E♭ an octave lower, just 49 ms after the bass. Both hold C5. The preceding turn over D♭ already changes at 2.58 s. [Timing of each voice](../round035/hearing/README.md)

| Arrival in F minor | Previous reading | R036 |
|---|---|---|
| Organ, C major | [R034](http://127.0.0.1:8785/listen/prepare-organ-major-base) | [Earlier third](http://127.0.0.1:8785/listen/prepare-organ-major-earlier) |
| Organ, C minor | [R034](http://127.0.0.1:8785/listen/prepare-organ-minor-base) | [Earlier third](http://127.0.0.1:8785/listen/prepare-organ-minor-earlier) |
| Harpsichord, C major | [R034](http://127.0.0.1:8785/listen/prepare-harpsichord-major-base) | [Earlier third](http://127.0.0.1:8785/listen/prepare-harpsichord-major-earlier) |
| Harpsichord, C minor | [R034](http://127.0.0.1:8785/listen/prepare-harpsichord-minor-base) | [Earlier third](http://127.0.0.1:8785/listen/prepare-harpsichord-minor-earlier) |

All four R036 examples were regenerated at seed 28001. The old side uses saved R034 performances. Each keeps its exact MIDI from the [planning experiment](../round035/takes.json). The right thumb replaces finger three on E♭4 before D♭ without changing a single earlier strike or lift on these four examples. Subsequent contacts and the turn differ. The links use the site's saved-performance format. The [worker replay](worker.json) independently submits the four ordinary requests from the score with no saved playing.

Other studies on the same instrument include [A♭ to G major](http://127.0.0.1:8785/listen/ground-ordered-major-after), [A♭ to G minor](http://127.0.0.1:8785/listen/ground-ordered-minor-after), [3.12](http://127.0.0.1:8785/listen/study312), [the left-hand turn](http://127.0.0.1:8785/listen/flank-major-pince), [alternating attacks](http://127.0.0.1:8785/listen/alternate), [a sixteen-event memory](http://127.0.0.1:8785/listen/history-sixteen-full), [the sustained inner D](http://127.0.0.1:8785/listen/release-held-closing) and [its renewal](http://127.0.0.1:8785/listen/release-renewed-closing).

## What changed

The original reservation search tries to solve the cadence while keeping the keys and fingers fixed up to the start of the 763. A later ordinary attempt can succeed by withdrawing an ornament. **Every ordinary solution still takes priority.** When all fail, the [new rule](prepare36.py) checks the existing proposals again with one extra written chord available. It never redraws the music or the seed. A wholly new statement, a split predecessor or a new request for a continuation cannot supply that chord. The change is in the common player and has no dependency on how the score was entered.

The reader freezes every earlier voice, key attack, full release and finger transfer before that chord. The entire left hand, clock, bass, registration and figures stay fixed. The ordinary proof still checks both directed motions, the exact common pitch, the sounding local third and physical and contrapuntal obligations. A successful rescue reports the new cutoff in `ground28.start`, the original approach in `ground28.approach`, and the actual number of locked contacts in `ground28.pinned`. A failed rescue returns the original performance. [Order and refusal test](boundaries.json)

The lab can plan a counted score of up to 32 written bass positions including the finish as a whole. For an ongoing or longer performance, the continuation solver already has a played history and a cut. It retains its existing rules. [Streaming regression](continuity/README.md)

## Results and limits

The R035 diagnostic preceded integration. Fresh means unseen at the start of that test. The integrated player replays the same exercises. A complete reading requires every written arrival to pass the [voice and contact tests](../round035/README.md#what-counts-as-correct).

| [Native replay](replay.json) | Complete readings R034 → R036 | Correct arrivals R034 → R036 | Unchanged MIDI and fingers |
|---|---:|---:|---:|
| Original four bass lines | 65 → 82 of 96 | 179 → 219 of 240 | 79/96 |
| [Eight additional lines](../round035/transfer/README.md) | 66 → 94 of 96 | 202 → 238 of 240 | 68/96 |

Seven additional lines improved. Collapsing the 4/4 transposition leaves six improved bass shapes, four of them outside F minor and the shared shape. On the additional lines, 26 gains required different preceding contacts, two only a different preceding fingering. Two more ornament positions were omitted. The two unresolved major arrivals in A minor reattack the upper E.

Across both panels, [all 76 repaired arrivals](activity/README.md) play just two new upper notes while holding the common tone. In [R037](../round037/README.md#listen) you can hear what happens if the hand adds a turn after both notes have sounded.

* On [288 controls](controls/README.md) four organ readings changed, repairing eight joins. Exact assigned holds in C♯ minor rose from 86 to 94 of 96. Two harpsichord joins still break. Four requests share one ground and yield two different schedules.
* [Ordinary and dance regressions](ordinary/README.md) preserve 208 MIDI and finger pairs and 720 dance deliveries. The dance comparison checks timing and performance, with physical verification of current fingers. Chaconne versus passacaille remains at chance in the [title test](../round033/recognize/README.md).
* The [historical retry check](parity.json) still records the R034 change on the descending tetrachord. Seed 71302 succeeds on the first attempt. Replaying the previously delivered seed 71303 reproduces the old answer. All 185 direct and 220 adapter deliveries match [at their exact historical seeds](accepted.json).
* The standard and diagnostic pages use the same model. All 36 figure checks passed. In the browser the descending tetrachord played three sections. The chromatic lament and a custom example with a rest also played. [All 151 listening links](routes.json) preserve their earlier scores and scheduled notes. The [browser sampler](sound.json) measures differences in the rendered music. These tests establish neither human preference nor a period rule about the amount of ornament.

## Reproduce

Use the existing Python 3.14 environment and [local lab](../../dev/README.md). Build [R034](../round034/README.md#reproduce), its stress panel and the [R035 measurement](../round035/README.md#reproduce), including [the additional exercises](../round035/transfer/README.md#reproduce). The controls, hearing and analysis files contain the exact scope of each check.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round036
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/boundaries.py" "$player"
.venv/bin/python -IB "$D/replay.py" "$player"
.venv/bin/python -IB "$D/activity/check.py" "$player"
.venv/bin/python -IB "$D/controls/run.py" "$player"
.venv/bin/python -IB "$D/continuity/check.py"
.venv/bin/python -IB "$D/ordinary/verify.py"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# This strict historical comparison returns 1 at the known R034 retry difference.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round034/accepted.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8785 --player "$player" \
  --takes "local/round036/takes-$(basename "$player")/links.json"
~~~

Run these from another terminal.

~~~sh
D=pretrain/round036
player=local/round036/player-cda27cae649a
node pretrain/round028/worker.mjs 8785 "$D"
node "$D/routes.mjs" 8785
node dev/check.mjs 8785
node dev/check.mjs 8785 --plain
node dev/check-figures.mjs 8785
node dev/check-play.mjs 8785
node pretrain/round028/sound.mjs 8785 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~
