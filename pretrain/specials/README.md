# A close on the fifth and a clear bass

The fifth can be a place to stop while the primary tonus remains in force. The player can hold that distinction across a phrase, make the arrival major or minor, and return to the original tonic. **Minor is available when written or requested.** The attempt to predict it automatically failed its test. The separate left-hand study can propose one short lower ornament. Placement remains experimental.

Start with the [34 examples and contrasts](EXAMPLES.md), the [score witnesses and counts](CADENCE-SOURCES.md) or the [left-hand evidence](left/README.md). This is an optional study of the guarded, fixed-plan player. The shared reader, MR06 and all their defaults are unchanged.

## A♭ to G in C minor

| Voice | Over A♭ | G as V | G as v |
|---|---|---|---|
| Highest | F5 | D5 | D5 |
| Middle | C5 | B♮4 | B♭4 |
| Lowest upper voice | G4 | held G4 | held G4 |
| Bass | A♭2 | G2 | G2 |

The seventh over A♭ becomes an octave class above G without another attack. The F moves down a third. Sending F up to G would change the requested voicing. In the paired example only the B changes. The tempo map and every attack and release time agree.

From the checkout or extracted archive root, use Python 3.14 with [NumPy](../../player/requirements.txt).

~~~python
from pretrain.specials.perform_study import perform

opts = dict(key="Cm", meter=4, bpm=70, seed=813)
major = perform("C3:53*2 Ab2:763*2 | G2:85n3*4", **opts)
minor = perform("C3:53*2 Ab2:763*2 | G2:85b3*4", **opts)
home = perform("C3:53*2 Ab2:763*2 | G2:5*2 C3:53*2", landings={2: "v"}, **opts)
print(home["cadential"]["tonus"])
~~~

To write MIDI and the audit trail, specify unused filenames.

~~~sh
echo '{"config":{"text":"C3:53*2 Ab2:763*2 | G2:5*2 C3:53*2","key":"Cm","meter":4,"bpm":70,"seed":813},"landings":{"2":"v"}}' | python3 -B pretrain/specials/perform_study.py --midi example.mid --performance example.json
~~~

`landings` selects a zero-based bass attack in the expanded input, counting each written bass once even when figures subdivide it. The attack must follow another and form a root-position chord on the fifth of the stated key. Specify `V`, `v`, `auto` or `pass`. A written third, including a plain 3, has priority. A conflict raises an error. Use a bare bass or a 5 to leave the third to the player. A `pass` removes the special close there. The ordinary player can still treat that chord as an approach to a later tonic. The trace shows primary key, local root, actual third, motion, changed figures, editorial probabilities and any immediate change of third over the same bass class.

## What the player does

* **Simple sixth.** In [Schulenberg 3.12, p. 22](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_chapters.pdf#page=22), G falls to F♯ and E rises to F♯. A descending diatonic semitone to the fifth with a major sixth in a first inversion calls for this direct upper step. Forbid doubling the departing bass in the grip and the intervening ornament unless the figures demand it. Check the actual last and first contacts. Both statements keep their hemiolas. D–D♯ calls for a different reading.
* **Seventh resolving to sixth.** With `Ab2:7-6*2` the prepared G can resolve to F before the bass changes, then lift to G. This is the succession described in [Quantz, chapter XV, §§32–33](https://dikmans.net/hpp/quantz/Quantz-on-the-Half-Cadence-v2.pdf#page=1). His embellishments concern an upper part in a slow movement. The earlier [Bianciardi rules discussed by Miles, pp. 164–165](https://etheses.bham.ac.uk/id/eprint/5149/4/Miles14PhDVolume1.pdf#page=188) give context for the major sixth expanding to an octave.
* **Simultaneous seventh and sixth.** The separate `763` rule takes the precise four voices requested above. The two de la Rue examples in [the casebook](EXAMPLES.md#which-g-stays-down) involve related retained sevenths but different moving voices. This is a specified solution. Its frequency in period practice is unknown.
* **Other approaches.** A whole tone, an approach from the local dominant, a departure from home, or an ascending semitone can reach the fifth. A written destination can force the local role. Automatic treatment requires the specific shapes above, an ending, or a sustained fifth with context. A long ordinary V going directly to I or VI within the phrase stays with the ordinary player. A same-root change of third is a continuation. Repeated grounds with ambiguous boundaries can use `pass`. The algorithm has no text or rhetorical analysis.
* **Which third.** For a clear close with no written third, the conventional default is major. The earlier exception has its own path. In [Torres, *Reglas generales* (1702), first treatise, chapter VII, p. 10](https://s9.imslp.org/files/imglnks/usimg/e/e9/IMSLP152732-PMLP279936-Torres_Reglas_generales_de_acompa%C3%B1ar_1702.pdf), the first tono has its intermediate close on A and its final on D. That distinction motivates retaining both levels. The specific evidence for **C natural over A** comes from [Phinot’s Gloria, m. 115](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0012_2.mei#L6374-L6549). A four-part A minor, a general rest, then the same A minor make a strong candidate. Calling it a half cadence is our interpretation. The written accidentals belong to these editions.
* **Bass ornament.** [Torres, final chapter, advice 5–7](https://s9.imslp.org/files/imglnks/usimg/e/e9/IMSLP152732-PMLP279936-Torres_Reglas_generales_de_acompa%C3%B1ar_1702.pdf#page=163) counsels restraint with both hands. [Gasparini’s objection to bass diminution, in translation](https://musiquebaroque.festesdethalie.org/wp-content/uploads/2024/11/Notes-on-playing-continuo.pdf#page=1), gives a reason to keep a plain control. [D’Anglebert’s table](https://ks15.imslp.org/files/imglnks/usimg/8/82/IMSLP110970-PMLP43812-D%27Anglebert_-_Pieces_de_Clavecin_(1689).pdf#page=6) supplies a possible short pincé shape. The following register, duration and clearance limits are engineering choices.

Use `steps="off"` for the parent, `"rules"` for the protections alone, `"interval"` for short context or `"learned"` for the study. The last is the study's default. It applies a bounded motion cost to semitones and selected local approaches. A separate fit for editorial cadence marks scales this soft preference. Neither model can relax a voice-leading rule. Setting `mr06=True` requires the local MR06 research copy. Each public call runs in an isolated child so the parent process retains its imports and working directory.

For the other study, try `perform("C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2", key="C", meter=4, bpm=70, seed=813, steps="off", left="keyboard")`. The alternatives are `left="off"` (default), `"clock"` and the separately trained `"ensemble"`. When asked for one ornament, rank admissible positions by estimated mordent probability. This request sets a budget of one. No frequency of spontaneous ornamentation is implied.

After a complete reading, try only an interior, undivided consonance at C3 or higher lasting ½–1½ quarters. Avoid adjacent semitones, repeated bass notes, cadences, a busy left hand, crowded register, competing attacks and chromatic clashes. Keep the original attack and release boundary, recover the principal for at least 310 ms and 55% of its sounding duration, and solve the entire fingering again. Check the unchanged upper notes, tempo and written bass attacks from the MIDI. Decline if no position works. This is an offline addition, so the right hand has no simulated reaction to the ornament. The MR06 trace, where present, describes the parent before that addition. Use `specials.midi` for the final MIDI digest.

## What learned and what failed

The [protocol](PLAN.md) and [left-hand protocol](left/PLAN.md) precede fitting. Scores used for one older component may appear in this study. The work splits test the new predictors, and the listening bank is a regression set. Lower prediction loss is better.

| Decision | Evidence | Result |
|---|---|---|
| [Upper-part motion](step-checks.json) | 86,982 windows, 20,414 semitone movements. 247 train, 64 development and 64 test groups. 121,301 training part pairs | On 5,069 held semitone pairs, mean loss across works fell from 1.422 to 1.210 nats. 56 works improved and 8 worsened. Shuffled labels scored 2.013. |
| Major sixth above a falling semitone | 614 held opportunities, 133 whole steps to the octave class | Loss fell from 1.600 to 1.439. Duration without register did slightly better at 1.434. Brier loss for the rising tone fell from .171 to .153. [External results](cadence_source_checks.json) include reversals on Peri and Dowland. |
| [Marked destination](fifth-checks.json) | 1,006 training cases. Predict HC, authentic on the fifth, or other. The last includes unmarked harmonies | Pooled loss fell from .476 to .335 in five held works and .542 to .337 in twelve Corelli Op. 3 works. Only three held labels were HC. All 115 HC labels in the main pool were major. This model cannot establish the rarity of earlier minor arrivals. |
| [Encoded early third](third-checks.json) | 266 supported training thirds, including 8 minor and 6 major after a descending semitone | Held loss .610 lost to .572 from home mode alone. Only one held descent qualified. Probability is shown for diagnosis only. |
| [Bass placement](left/checks.json) | 70,312 low attacks across 333 scores, 828 marks or grace hosts. The direct keyboard fit used 19,595 attacks and only 17 single mordents | All twelve held J. S. Bach suites improved. Equal-collection loss .11343 lost to .10561 from register and clock. Family prediction improved. Ensemble bass remains separate. |
| [Return timing](returns.json) | 105 ACoRD performance MIDI takes, works 001–003. Of 7,523 candidate anchors, six lower returns survived, all from three sites in one player’s first work | Grouped onset spacings 90.755 and 80.469 ms. The timings are a narrow calibration. There is no independent player check. |

The part predictor smooths signed upper displacements against progressively simpler contexts. Its inputs are bass motion, starting interval, notated durations and register. The [weight file](steps.json) also records five training contours recurring in at least three works. The direct rise occurred 720 times in 157 works. Interior contours are retained for inspection. The study uses the endpoint model only. No ornamental path is copied from an example.

### Emitted sound

[Matched results](playback-checks.json) cover 47 cases, six settings, two players and fixed seeds. The first attempt passed 34 and 35 cases. A right-hand ornament could double the sensitive bass after grip selection. Checking that pitch during ornament choice and coverage during the existing retry fixed those losses without changing the fitted weights. A final classification check removed spurious intermediate closes before a tonic return in a dance and *Lamento della ninfa*. The same bank was reused throughout.

* Both parents passed 43. The final cadence study passed **44 of 47** on each player and kept all previous successes. Rules alone also passed 44. The full weights changed 15 MIDI files relative to rules alone and 33 relative to the parent on each player. Counts of changes do not measure taste. The three shared failures were insufficient figure duration in `dance-816` and `morte-flat`, and an unprepared entry in `euridice-d2`.
* The bass proposal changed five of 43 parent readings on each player. **All five matched the simpler clock model’s choices.** The trial checks a physical gesture. It gives no evidence of better placement. On one changed take the preceding pluck with room energy in the next 60 ms was 6.21 and 6.65 dB below an intentionally overlapping control at the two changes. This isolated measurement omits release samples. Full listening renders include them. A listener still has to judge clarity.
* No new defaults. Keep the minor predictor diagnostic and the bass policy opt-in. The next judgment concerns whether one can follow the bass through the phrase.

## Reproduction

Run from the root with validation enabled. Use the installed Python environment for the unpacked archive. The first two tests need no source collections, private player or samples.

~~~sh
python3 -B pretrain/specials/check.py
python3 -B pretrain/specials/left/check.py
~~~

The remaining steps use the private research layout. See the [extraction instructions and credits](CADENCE-SOURCES.md#reproduction-and-credits) and [keyboard instructions](left/README.md#use-and-reproduce). Choose fresh run and listening directories.

~~~sh
P=.venv/bin/python
D=pretrain/specials
O=local/specials/rebuild
"$P" -B "$D/fit_steps.py" --out "$O"
"$P" -B "$D/fit_fifths.py" --out "$O"
"$P" -B "$D/fit_thirds.py" --out "$O"
"$P" -B "$D/fit_returns.py" --out "$O"
"$P" -B "$D/left/check.py" --data local/specials/left
"$P" -B "$D/check.py" --mr06
"$P" -B "$D/study_bank.py" --out "$O/player"
"$P" -B "$D/study_bank.py" --mr06 --out "$O/mr06"
"$P" -B "$D/listening.py" --source "$O/mr06" --out "$O/listen"
"$P" -B "$D/score_clips.py" --out "$O/scores"
"$P" -B "$D/package.py" "$O/Continuo-Specials.zip"
~~~

The final local banks are `local/specials/runs/roles` and `roles-mr06`. [The report builder](playback_report.py) also reads the archived initial and intermediate runs. The audio scripts require FFmpeg and the existing VCSL 8′ harpsichord bank. The local listening guide distinguishes direct CRIM readings from newly played reductions. Tuning is A415 quarter-comma meantone. MIDI playback elsewhere depends on the receiving instrument.

Retain the [reference credits and license information](../../player/SOURCES.md), [ACoRD terms](../../player/ACoRD-LICENSE.txt), [casebook sources](EXAMPLES.md), [corpus credits](CADENCE-SOURCES.md) and [keyboard credits](left/README.md). The derived noncommercial research models retain CC BY-NC-SA 4.0 and individual source notices. No source recordings, score archives, sample bank or human review materials are bundled.
