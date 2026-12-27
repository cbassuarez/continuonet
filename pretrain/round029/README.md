# ContinuoNet R029

[Play locally](http://127.0.0.1:8779/labs/continuonet/) · [Open C minor ground](http://127.0.0.1:8779/labs/continuonet/#k=Cm&m=4%2F4&n=0&s=71102&b=C3*2+F2%3A6*2+%7C+Ab2%3A763*2+G2%3A85n3*2&i=harpsichord&q=76&t=micro&r=mixed&c=key&f=C3*4&e=1) · [R028](../round028/README.md) · [Plan](PLAN.md) · [Checks](receipt.json)

**One player can now finish a phrase in one request and start the next from the keys and fingers it actually left occupied.** The previous layer may prepare a resolution in its preview. The continuation must deliver that pitch in the same voice on the incoming downbeat. The model can solve a new entrance, place free upper support slightly later or take up to 80 ms between statements. A failure stops the proposed join. The local page retries through that same player. No release files or production controls changed.

## Listen at a return

| Three joined statements and the written finish | Listen for |
|---|---|
| Harpsichord [V](http://127.0.0.1:8779/listen/continued-harpsichord-major) · [v](http://127.0.0.1:8779/listen/continued-harpsichord-minor) | In V the second statement starts at 6.64 s after a 48 ms wait. At 11.86 s G4 stays down while C5 and F5 descend to B4 and D5 above G2. In v at 10.89 s the inner third lands on B♭3 with D4 and G4. |
| Organ [V](http://127.0.0.1:8779/listen/continued-organ-major) · [v](http://127.0.0.1:8779/listen/continued-organ-minor) | At 6.33 s in v the bass enters first. The upper support waits 91 ticks. G4, C5, F5 arrive at G4, B♭4, D5 at 10.95 s. The V version uses the same ascending order on its second and third approaches. |
| [Ordered V](http://127.0.0.1:8779/listen/ground-ordered-major-after) · [Ordered v](http://127.0.0.1:8779/listen/ground-ordered-minor-after) | The previous single-solve pair with the requested ordering from the outset. Listen at 4.76 s. |
| [3.12](http://127.0.0.1:8779/listen/study312) · [left-hand turn](http://127.0.0.1:8779/listen/bass-pince) · [alternating strokes](http://127.0.0.1:8779/listen/roll-rasgueado) | Earlier explicit studies. |

The four new recordings of key events are examples from the development panel. Their textures and clocks vary. They are not a blind trial. [Source hashes, keys and times](takes.json) include full MIDI verification before the site's 2.5 ms saved-take rounding. A saved link recalls an exact encoded performance. Play from a fresh editable score uses independent future draws.

## What survived

The two earlier panels led to [protection of the written arrival](REFINEMENT.md) and [withdrawal of an obscuring ornament](REFINE2.md). Only the last panel was fresh for the final model. Each has four original lines plus a paired major/minor harmonic exercise, two keyboards and four practices, with one three-job chain per cell. Repetitions are not independent works.

| Panel | Physical and directed joins across all three jobs, direct | With fingering alone | R029 | Whole pauses / accepted joins | Released pauses using delayed free support |
|---|---:|---:|---:|---:|---:|
| [C minor development](chains.json) | 2/48 | 6/48 | 47/48 | 39/95 | 24 |
| [G minor development](confirm-results.json) | 0/48 | 2/48 | 48/48 | 32/96 | 21 |
| [E minor confirmation](verify-results.json) | 2/48 | 10/48 | **48/48** | 49/96 | 10 |

One C-panel job declined ordinary coverage before the entrance search. The [independent replay](audit/README.md) confirms 38 earlier pairs including 39 promised motions. [Short segments and corruption tests](audit/HISTORY.md) verified 25 jobs and rejected 30 malformed histories. [Trying extra seeds](rival/README.md) completed 13/48 confirmation chains. On the 60 jobs with identical incoming history the retry arm used 129 proposals for 28 successes, the prepared arm 133 for 60. Timings are single-run measurements.

The [sounding overlap audit](overlap.json) checked each seventh directly on the retained notes. In confirmation, 45/48 complete movements became 48/48, and 43/48 with both full chords sounding at least 80 ms became 47/48. Upper contacts fell from 215 to 202 on the approach and from 243 to 216 on arrival. In the G panel one formerly successful 80 ms overlap failed that stricter measure. This is no evidence for a general increase in floridity. The planner can change the unplayed future, including tempo on 61 and left-hand actions on 47 of the 144 confirmation jobs. It cannot reassign an already played key. A separate [prospective exchange study](prepare/README.md) gained no complete fresh readings in 192 tests. The [learned waiting preference](breath/README.md) deteriorated on both held works. Both remain disabled.

**Known limitation in this seal.** [A rest or bare-bass direction outside a cadence](edits/README.md) can suppress protection at the cadence. Five occurrences involve two seeds. The projected schedules and physical contacts still agree. The figures in the table above are for unedited scores.

## One model and one transport

The [reader extension](join29.py) works directly in Python. Give an opening job a score, one or more repetitions, two notes of preview as its finish and `continuation={"keep": n}`, where n counts retained written bass events. Supply the resulting `p["round024"]["join29"]["after"]` as the next job's `continuation["after"]`. Set keep to None on the final job with its written ending. The [hand solver](contact/README.md) prepares the actual clipped releases and substitutions, then freezes the past. The checked retained witness lives under `after.body.physical`. The full source MIDI includes the preview and cannot substitute for that witness. [clock29.py](clock29.py) demonstrates complete reconstruction. The planner retains recent whole blocks through the 1.1 s interaction horizon. A state digest detects damage and is not authentication.

On loopback, short counted pieces with at most 32 positions use one call. Longer or open-ended pieces retain a winning hand between worker requests. The [local transport](../../dev/sequence.py) passes the cut, edited schedule and previous result and applies the verified wait. There is no emergency unverified repeat. If a request misses its scheduling deadline, playback closes at the last verified boundary. The page preserves the original drawing, audio clock, instrument, notation and worker.

[Real playback](live.json) verified 13 open and 36 counted bass positions, including the last round and final C. Replaying the winning requests recovered all 241 sampler contacts, with timing error below 1e-8 s. The counted reading included 16 and 48 ms waits. [All 36 figure buttons](receipt.json), the descending tetrachord, chromatic lament and an organ rest played. [Seventeen saved routes](route.json) followed the score, [57 standard worker requests](worker.json) regenerated, and the [185 direct and 220 adapter cases](parity.json) retained prior results. The [sampler tests](sound.json) establish signal and differences, not listener preference.

## Reproduce

Run from the repository root with the R028 parent archive, Python 3.14 environment, sibling site checkout and warm runtime cache. The first four JSON panels are pinned by the files that generated them.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round029
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/pilot.py" "$player"
for test in chains confirm verify; do
  .venv/bin/python -IB "$D/compare.py" "$player" "$test"
done
cp "$player-pilot.json" "$D/pilot.json"
cp "$player-chains.json" "$D/chains.json"
cp "$player-confirm.json" "$D/confirm-results.json"
cp "$player-verify.json" "$D/verify-results.json"
.venv/bin/python -IB "$D/overlap.py" "$player"
.venv/bin/python -IB "$D/audit/run.py" "$player"
.venv/bin/python -IB "$D/audit/history.py" "$player"
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8779 --whole \
  --takes "local/round029/takes-$(basename "$player")/links.json"
~~~

In a second terminal, with D and player set as above, run the following. A live probe is a fresh performance and replaces the saved observation. Preserve an earlier capture separately when comparing.

~~~sh
node "$D/links.mjs" 8779
node "$D/live.mjs" 8779 live
.venv/bin/python -IB "$D/clock29.py" "$player"
node pretrain/round028/worker.mjs 8779 "$D"
node dev/check.mjs 8779
node dev/check.mjs 8779 --plain
node dev/check-figures.mjs 8779
node dev/check-play.mjs 8779
node pretrain/round026/route.mjs 8779 "$D"
node pretrain/round028/sound.mjs 8779 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~
