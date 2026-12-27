# ContinuoNet R026

[Play the research instrument](http://127.0.0.1:8775/labs/continuonet/) · [Saved readings](takes.json) · [Verification](receipt.json) · [R025](../round025/README.md) · [Plan](PLAN.md)

**A finger can prepare a change of harmony without rewriting the release of an earlier key.** This is part of the ordinary player. Both keyboards, all four ornament practices, the Python entry points and the existing site worker use one archive. Production is unchanged.

## Listen

Each link opens the usual score with a saved performance. Play through the indicated time. These selected examples have measured differences in the site's sampler. They have no listener ratings. In the organ examples the new proposal gives two free supports about 20 ms more time. The much clearer audible difference is the resulting continuous upper voice and changed gesture through the bass change.

| Compare | Listen for |
|---|---|
| [Before](http://127.0.0.1:8775/listen/offbeat-major-before) · [V](http://127.0.0.1:8775/listen/offbeat-major-after) · [Before v](http://127.0.0.1:8775/listen/offbeat-minor-before) · [v](http://127.0.0.1:8775/listen/offbeat-minor-after) | **6.17 s**, harpsichord. Over A♭ the hand preserves the lifted F's original duration and holds G through the change to G in the bass. C goes to B♮ or B♭. C minor remains the primary tonus. |
| Organ [before](http://127.0.0.1:8775/listen/flight-major-before) · [V](http://127.0.0.1:8775/listen/flight-major-after) · [before v](http://127.0.0.1:8775/listen/flight-minor-before) · [v](http://127.0.0.1:8775/listen/flight-minor-after) | **5.84 s**, B minor. The common F♯ stays down as G falls to F♯ in the bass. An extra 29 ticks of travel for the other fingers in the approach lets the earlier G keep its release. |
| [Original](http://127.0.0.1:8775/listen/release-major-before) · [Earlier release respected](http://127.0.0.1:8775/listen/release-major-after) · [Minor third](http://127.0.0.1:8775/listen/release-minor-after) | At 5.90 s the organ reaches G after a short pickup. A one-tick discrepancy much earlier had vetoed the entire new ending. |
| [Other approach](http://127.0.0.1:8775/listen/support-major-before) · [Prepared](http://127.0.0.1:8775/listen/support-major-after) | A separate B minor exercise, arriving at 5.94 s. |
| [Cue hidden](http://127.0.0.1:8775/listen/return-8-hidden) · [Cue heard](http://127.0.0.1:8775/listen/return-8-full) | **9.43 s**, the fourth bass of the second statement. The earlier observation changes one A to seven attacks. The complete earlier performance, all grips, left hand and tempo agree. This is the explicit R025 return study. |
| [Dotted](http://127.0.0.1:8775/listen/pulse-dotted) · [Even](http://127.0.0.1:8775/listen/pulse-even) · [Three](http://127.0.0.1:8775/listen/pulse-three) | The same first three keys at three attack schedules, with identical bass, register, grips and clock. No general dance attribution has passed. |
| [3.12](http://127.0.0.1:8775/listen/study312) · [Suspension](http://127.0.0.1:8775/listen/suspension) · [Bass turn](http://127.0.0.1:8775/listen/bass-pince) · [Breath](http://127.0.0.1:8775/listen/gap-major-move) · [Return stroke](http://127.0.0.1:8775/listen/roll-rasgueado) | Compare the existing held-note, left-hand, travel and gesture studies. All 66 [earlier performances](../round025/README.md#listen) retain the same names and notes here. |

## What changed in ordinary playing

The [hand study](binds/README.md) isolated an understated problem. The same attack and pitch in a proposed ending could cause the solver to recompute an earlier release. A single tick was enough to break the guarantee. R026 makes one additional offer for a refused terminal 763 that would change an earlier attack. It reuses recorded earlier releases, preserves the full original end of a crossing support, and can calculate the shortest feasible uniform wait for fresh supports in a compact attack. The held seventh's entrance is fixed. The full solver and an independent comparison of earlier notes, releases, finger exchanges, heard feedback and the whole left hand may still reject the offer. An unsuccessful attempt leaves the original performance intact. The R025 repair handles a different refusal. The two share the same locked solve.

| Terminal exercise | R024 | R025 | R026 |
|---|---:|---:|---:|
| Short 2/4 | 89/96 | 96/96 | 96/96 |
| Targeted preparation and spacing | 162/192 | 184/192 | 192/192 |
| Additional 16 lines | — | 87/96 | 96/96 |

The figures count the [specific held-voice and motion test](checks.json). All these requests already had playable harmonies. Seventeen additional holds preserved 497 prior or left-hand assignments, including four silent transfers. The nine follow-up repairs came from four new designs. Every change used one of three previously difficult seeds. The 32 additional fresh draws needed no help. None of this estimates prevalence in repertoire. The minor arrival remains explicit. These results supply no general reason to ornament a half close more heavily than a tonic.

## What was trained

* The [upper keyboard bank](banks/README.md) has 111,567 sign opportunities, 1,370 marks and 24,880 overlapping pulse paths in 141 training groups. On like-for-like filters that is 1.65 times the opportunities and 3.65 times the marks of the narrower R024 subset. Eight additional works had no match in the earlier checked ledgers or cache. Written placement, internal motion and the last interval transferred. Family and first-strike timing did not. This is evidence about written music. The new tables do not choose automatic ornaments.
* The [scale audit](scale/README.md) counts 30,920 coefficient slots in R025, of which blocks containing 17,484 reached scoring in ordinary calls. R026 changes the hand algorithm without adding fitted assets to the archive. Every S01 development and test group had some earlier edition-path overlap with R008 training or R021 probes. Keep within-study separation distinct from whole-project novelty. The 10× independent evidence target remains open. No new instrument recordings were added.
* The [pace study](pace/README.md) checks the old cue against estimated tempo, activity rate, alternate takes and exact reassignment. Remembering activity helps prediction, but one held work favors a neighboring take by the same player.
* The [recurrent correction](sequence/README.md) uses full and truncated backpropagation, mixed precision and rounded backward signals. The 16-unit reference beats the causal summary on two previously studied evaluation works. The timing-only recurrent control beats it on one. Eight-bit storage matches every tested threshold decision and all 18 paired player trials. Four bits changes 15 of 2,874 held draws. Five changed performances fail the physical comparison. The learned correction remains offline. A full paired offer in the player is a stronger test than an improvement in the loss function.

## Use and verify

Run from the unpacked checkpoint using the project interpreter. The ordinary research player uses the new preparation by default. The retained evidence key is compatible with R024 consumers.

~~~python
import reader

p = reader.chains("C3*.5 Bb2*1.5 | G2:n3*2 | C3*.5 Bb2*1.5 | F2:6*2 | Ab2:763*2 | G2:85n3*2",
                  key="Cm", seed=25636, instrument="harpsichord", meter="2/4",
                  school="diruta", bpm=106, timing="micro")
assert p["round024"]["binds26"]["selected"]
assert not p["round024"]["details"]["approaches"][-1]["faults"]
midi = reader.verified26(p)
ledger = reader.performance(p)
~~~

## Verification

The [parity panel](parity.json) compared 185 complete ledgers and MIDI outputs and 220 ordinary bridge responses against R024. Four first attempts declined and recovered at the same seeds. The [worker](worker.json) regenerated the ten earlier and sixteen new intervention readings directly from requests. [Web Audio](sound.json) checks cover 36 contrasts. [Playback checks](route.json) follow the actual score into the second statement and through both kinds of cadence. All 36 figure buttons played. This is a local research checkpoint without public deployment or physical keyboard testing.

Build the [R025 parent](../round025/README.md#verification) first. Original validation ledgers and pinned study files are needed to reproduce the comparisons. The archive runs independently. The project source credits and noncommercial share-alike terms apply, including [ACoRD](../../player/ACoRD-LICENSE.txt) and [training sources](../../player/SOURCES.md).

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round026
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB "$D/check.py" "$player"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py player local/round025/player-1acd560c21ab "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8775 \
  --takes "local/round026/takes-$(basename "$player")/links.json"
~~~

In a second terminal, generate the debug reference before comparing the ordinary page with it.

~~~sh
D=pretrain/round026
node pretrain/round025/worker.mjs 8775 "$D"
node pretrain/round024/sound.mjs 8775 "$D"
node dev/check.mjs 8775
node dev/check.mjs 8775 --plain
node dev/check-play.mjs 8775
node dev/check-figures.mjs 8775
node "$D/route.mjs" 8775
.venv/bin/python -IB "$D/receipt.py" local/round026/player-536b00dd570f
~~~
