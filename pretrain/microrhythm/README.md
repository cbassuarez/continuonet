# MR01 · Croches, diminutions and ornaments

Two independent timing experiments against Continuo R008 (`7d2abf2`). **Hold both for research.** Neither changes the shared player. No recordings or earlier listener choices were used as preference labels. The prior V20 decision on ornament length, choice of notes, harmonic supports, fingering and release policy stay in place. See the [plan](PLAN.md), [performance sources](SURVEY.md) and [inference instructions](INFERENCE.md).

## What to hear

In David Joseph Stith's [Ordre I](../../player/corpus14/french/README.md), the detector finds the same thirteen pitches at 17:48.8325 and 18:11.7025. The two excerpts in `listen/Stith-Couperin.wav` begin 1.5 seconds before each figure. These are cuts with short fades from Stith's CC0 recording, separated by half a second. The figure starts at 1.5 and 6.5 seconds. The pitch labels in the atlas are approximate sounding pitches relative to A440. They do not establish the written spelling.

| Occurrence | First four gaps, ms | Change of neighbor, ms | Last five gaps, ms |
|---|---|---|---|
| First | 85, 85, 55, 90 | 250, 270, 215 | 110, 65, 95, 65, 70 |
| Return | 95, 70, 75, 55 | 235, 255, 185 | 115, 65, 85, 65, 90 |

The slowing comes **inside** the figure. Treating each two-note oscillation separately would lose the timing of that transition. Another candidate in [Martha Goldstein's Rameau](https://commons.wikimedia.org/wiki/File:Jean-Philippe_Rameau_-_Gavotte_and_Variations_%282%29.ogg), track `w15_m95` at 33.9325 seconds, starts with gaps of 520, 255, 250 and 240 ms. It gathers into intervals between 55 and 95 ms. Neither example proves that the player intended a single named ornament. Both are training examples.

Open `atlas.html` locally to compare any two detections. Try elapsed time, then equal spans to compare how the time is allocated. Playback there synthesizes estimated pitches and measured onsets. The core filter deliberately hides uncertain candidates, including three-note returns. Choose all candidates to see them.

The new `listen/C-study.wav` uses a written line rather than a free improvisation. The first bar plays croches. At 2.72 seconds the next bar divides the beat further. At 5.44 seconds a C–D alternation changes to C–B. The notes and 1.50 s moving span are supplied. The timing heads place the internal attacks. This exercise uses an eight-foot harpsichord at A415 in quarter-comma meantone. It illustrates the fitted behavior, and provides no evidence about taste or the choice of ornament.

## How the models fared

### Inégales

[Moelants's figures 2–4](https://backoffice.biblio.ugent.be/download/2913928/6774376#page=5) provide separate estimates by tempo and by metrical position for eight harpsichordists playing six gavottes. Each musician contributes one row to [the table](moelants.csv). We modeled mean first-to-second gap ratios. The four positions average about 1.72, 1.59, 1.76 and 1.57. The fitted model adds shrunken position deviations to an interpolated tempo mean. No tempo-by-position cells, individual pair timings or serial correlations can be recovered from these margins. The eight folds omit a complete performer at a time. The score averages the squares of the errors of seven reported means within each player, then averages players and takes the square root.

| Mean-ratio predictor | Error |
|---|---:|
| Even | 0.688 |
| Single training mean | 0.223 |
| Tempo only | 0.224 |
| Scrambled positions and tempi | 0.226 |
| Fitted harpsichord marginal means | 0.217 |
| Existing mixed-instrument averages | 0.197 |

The fit improves slightly on a single mean. It does not establish superiority over the existing prior, which already incorporates the eight performers. These are measurements of the amount of inequality when explicitly requested. They do not teach when to turn it on.

For diminutions, [ACoRD](https://adamcho14.github.io/acord.github.io/) supplies 175 actual keyboard takes. The extraction keeps 2,792 paired observations including written bass controls and exposed upper lines. No written bass sixteenth pair occurs in training works 001–003. Only **23 inferred upper pairs** at 18 positions from four player codes trained the smaller-pair ridge, 22 from work 003. It predicts the signed fraction before the middle attack from direction, step size, continuation and meter. A separate explicit long-first projection floors the prediction at one half. The inherited player then adds its residual and enforces its own key and spacing bounds. The following errors are fractions of one pair, before that last playback step.

| Test | Pairs | Even | R008 prior | Signed fit | Long first |
|---|---:|---:|---:|---:|---:|
| ACoRD 004 | 24 | .102 | .133 | .148 | .122 |
| ACoRD 005 | 37 | .116 | .197 | .092 | .119 |
| Couperin, separate recordings | 46 | .080 | .136 | .122 | .118 |

On 005 the fit without meter is slightly better than the full signed fit. The signed advantage disappears when enforcing the expected direction. It reverses on Couperin. **Do not adopt this diminution rule.** The mixed-repertoire MIDI examples are timing observations with inferred rhythmic values. They lack labels of French inequality. The same players can occur across ACoRD works. The existing-rule comparison uses a neutral preference and slope, the prior pulse for MIDI and a fixed 0.7 s per quarter in the external check.

[The alignment](french.py) matches performed pitch peaks to each engraved upper voice, requiring agreement under two strength thresholds, clear adjacent pitches and support from surrounding pulse intervals. Written values are taken from [DCMLab](../../player/corpus14/score/README.md). The two recordings are [Stith and Schröter](../../player/corpus14/french/README.md). The timing checks use 46 sixteenth pairs plus seven eighth pairs retained for inspection. All are outside fitting. At the same B–A–G in the fifth prelude one alignment gives 395/250 ms and the other 210/215 ms. These are estimates on a 5 ms grid. Repeats, grace notes, changes of voice, octave images and local alignment drift can invalidate them. The algorithm fits one monotone path per voice, without assigning all repeats. The eighth prelude remains unused for the pair study.

### Ornaments

The [scanner](ornament_scan.py) visits 697 indexed harpsichord recordings, about 31 hours after cuts. It regenerates strong peaks on 505 Magnatune files, omitting the final 35 s of each, and uses hash-checked peak tables for the remainder. Nine tracks have no surviving candidate. Each detected event can belong to only one retained figure on a track. A slow opening may last up to 550 ms and an inner gap up to 340 ms, subject to a median gap of at most 185 ms. The detector admits a switch of neighbor and records an ambiguous doubled neighbor separately. It can merge adjacent figures or voices and miss weak, simultaneous or very slow ornaments. The scan is exhaustive within that detector and those files. It does not count every embellishment a musician would recognize.

| Detected contour | All candidates | Core |
|---|---:|---:|
| Three attacks returning to the initial key | 11,637 | 0 |
| Two alternating keys | 6,692 | 3,829 |
| Five attacks visiting both neighbors | 876 | 873 |
| Longer change of neighbor | 1,184 | 1,059 |
| Total | 20,389 | 5,761 |

An independent broadband onset check on 15 selected training examples found transients within 18 ms for 99 of 184 attacks, against 13 after a 30 ms displacement. Two examples had no matches. This is a limited timing check, without ground truth for pitch, voice or identity. Repeated exact pitch-and-gap signatures, weak four-attack rows, doubled pivots and every acoustic three-note return stay outside the fit.

For 412 of 479 core figures with at least eight attacks, one successive gap grew and another shrank by more than 15 ms. Median opening, interior and final intervals were about 205, 103 and 90 ms. In 427 of the 479, at least one gap was below the player's 84 ms minimum. The recorded extremes exceed what this particular model can play.

The long-figure fit has 3,614 examples from 13 performers. The V20 split reserves three performers for development and four for testing. Another four recordings supply a separate check, including two works by a training performer. Older players have seen some of this material. A piece can recur across players. These are tests of new weights on separated performers, with no claim of a new repertoire or independent human review.

The fitted target is the log of each gap less the figure's mean log gap. A weighted ridge uses planned length, relative position, attack parity, direction and distance from a change of neighbor. Each player receives equal total weight. Each of their figures has equal weight, shared among its gaps. Scores use that hierarchy and take the square root after averaging squared errors. Lower is better. The position control omits pivot and local step features. The old clock recursively predicts its next gap from its own prefix with preceding recorded figures on the track. It was designed for streaming two-key alternations and has less lookahead. These estimates condition on a supplied contour. They do not predict absolute speed, count or which notes to add.

| Held group | Figures | Even | Linear log ramp | Position | Old clock | Fitted mean | With residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 1,050 | .401 | .383 | .372 | .378 | .365 | .424 |
| Test | 874 | .487 | .456 | .442 | .443 | .431 | .486 |
| Test, eight or more attacks | 87 | .499 | .447 | .423 | .431 | .397 | .444 |
| Test, change of neighbor | 189 | .469 | .447 | .440 | .441 | .419 | .474 |
| Test, five-note turn | 116 | .473 | .500 | .506 | .506 | .488 | .563 |
| Separate recordings | 223 | .447 | .399 | .373 | .378 | .359 | .421 |

The fitted mean improves on the old recursive clock for three of four test players. Katherine Shao goes the other way. The observed-prefix clock scores .471 and the position shuffle .492 on the test rows. The improvement in mean timing is strongest on longer shapes. Five-note turns lose to even spacing. A whole residual curve sampled from training at 65% strength adds variation and loses much of the pointwise advantage. A random realization need not predict a particular performance. The audibility and value of that variation are unresolved.

For three-note returns, [the separate MIDI scan](short_scan.py) requires key-down and release evidence, a single bass window, no enclosing longer chain and no attack shared with pair observations. There are 61 training, 8 development and 35 test returns. Only five training figures start by going up. Work 002 supplies 58 of 61. A direction-specific estimate with shrinkage scores .125 on 005 against .154 even and .116 for a shared estimate. On 004 it loses to even spacing. The opening and return thresholds differ. See the symmetric filter check in `short-audit.json`. **Hold this estimate.** Do not generalize its asymmetry to every mordent.

## What survived in the player

All three arms completed the four repeated C grounds, four short sequences and one single-harmony control. All 27 MIDI files passed physical reset, finger assignment, bass, explicit figure and cadence checks. Each arm retained one weak-coverage flag and one approach flag. All controls agreed. Each intervention changed attacks in four of eight non-control attempts. The pair arm changed the note inventory on one ground through later choices. The short sequences provided no audible pair intervention. The simple paired-line exercise separately checks croches and sixteenths at the same tempo. The full runs alone do not establish an eighth-note effect.

Six matched oscillations changed timing with both endpoints stable. Three of their 24 gaps landed within about 1 ms of the 84 ms floor. The new timing consumes only a planned contour and an inherited time budget. Rejected attempts never supply a new learned history. The existing reader observes the keys it accepted. A later pulse can differ. The listening comparison uses identical local tempo, surrounding contacts, pitches, registration, gain and room. No listening result has been recorded. The probe limits and independent checks are in `checks.json`. The latest source tables and fitted artifacts stay under the local paths below.

## Reproduction and terms

Run from this checkout with the linked training archive available, Python 3.14, NumPy 2.4.2, FFmpeg and the Git object for R008. The listening renderer uses the verified R009 sample bank read-only. No network access is needed.

~~~sh
P=.venv/bin/python
D=pretrain/microrhythm
for step in pair_scan short_scan french ornament_scan atlas fit build; do
    "$P" -B "$D/$step.py" || exit 1
done
for arm in baseline pairs ornaments compare; do
    "$P" -B "$D/playback.py" "$arm" || exit 1
done
"$P" -B "$D/check.py"
"$P" -B "$D/excerpts.py"
"$P" -B "$D/listen.py"
~~~

Local measurements, source metadata and exclusions are in `local/micro-data`. The player copy, raw trial logs, MIDI, model, results, review and audio are in `local/rhythm/micro-01`. The model uses a pinned R008 player copy. Keep the existing review packet immutable and never randomize the same case a second time.

Retain [the source credits and modifications](../../player/SOURCES.md), [ACoRD terms](../../player/ACoRD-LICENSE.txt), [Magnatune](../../player/corpus15/magna/README.md), [Commons and Archive](../../player/corpus15/commons/README.md), [IMSLP](../../player/corpus15/imslp/README.md), [French recordings](../../player/corpus14/french/README.md) and [DCMLab credits](../../player/corpus14/score/README.md). ACoRD-derived timing weights and generated examples retain CC BY-NC-SA 4.0. The other sources retain their individual terms. The private study package has no source recordings, raw scores or sample bank. New adaptations include peak selection, score alignment, linking gestures, deriving gap statistics and residuals, fitting weights and rendering new demonstrations. No performer supplied preference labels or endorsed this study.
