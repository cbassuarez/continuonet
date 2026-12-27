# ContinuoNet R028

[Play R028](http://127.0.0.1:8778/labs/continuonet/) · [R027](http://127.0.0.1:8776/labs/continuonet/) · [Saved readings](takes.json) · [Checks](receipt.json) · [Plan](PLAN.md)

**The ordinary player can now carry the written seventh across a half cadence, play the ground again, and prepare a separate ending.** The first pass can be plain and later passes florid. The detailed correction applies to a fully figured 763 into a complete root-position 853 at a written boundary in minor. It keeps the primary tonus and reads the local third from the score. There is also an automatic search for a better fingering on a tight return. The released player and public site are untouched.

[Full-score playback on 8778](CONTINUITY.md) gives the same reader up to 32 counted positions together. Two fresh three-pass performances preserved every tie and passed continuous fingering. Larger and unlimited streams can still join incompatible hands. The saved readings below also work on 8778. Both servers use identical model bytes.

## Listen

[One short ornament](withdrawal/README.md) isolates a D–E–D in the inner voice at 2.36 s with identical earlier and later actions. The extra offer passed on just one of nine withdrawals on new exercises, so it remains a separate comparison.

Use Play on each saved reading. The first pair has the precise G–C–F in ascending order above A♭. The same G remains down when the bass reaches low G. C and F fall to the written third and D. The other examples rotate those same three parts through the hand.

| Reading | What to follow |
|---|---|
| Harpsichord [before](http://127.0.0.1:8777/listen/ground-ordered-major-before) · [V](http://127.0.0.1:8777/listen/ground-ordered-major-after) · [v](http://127.0.0.1:8777/listen/ground-ordered-minor-after) | Seed 71103. **4.76 s**. G4, C5, F5 settle into G4, B4 or B♭4, D5. The upper G4 lasts from 3.13 s until after 7.77 s. The two later approaches reuse the upper harmony in other octaves. |
| Organ [before](http://127.0.0.1:8777/listen/ground-organ-major-before) · [V](http://127.0.0.1:8777/listen/ground-organ-major-after) · [v](http://127.0.0.1:8777/listen/ground-organ-minor-after) | Seed 71102. **4.94, 11.21 and 17.36 s** in the major reading. Three right-hand contacts over the first A♭, then eight over each later A♭ with pitches outside the grip. Even the shortest full chord overlap across these three pairs exceeds 330 ms. Listen to the upper part approaching the final G before C minor returns. |
| Harpsichord [before](http://127.0.0.1:8777/listen/ground-keys-major-before) · [V](http://127.0.0.1:8777/listen/ground-keys-major-after) · [v](http://127.0.0.1:8777/listen/ground-keys-minor-after) | Same seed as the organ. At 4.94 s the major arrival moves D–E♭–D–E♭–D around the held key. At 11.21 s the middle approach never sounds all four notes together on the crossing G. This is a useful counterexample. |
| [Recovered minor reading](http://127.0.0.1:8777/listen/ground-restored) | Seed 71105. R027 had no valid performance. R028 withdraws optional approach activity and solves the full score again at the same seed. |
| [Chaconne source](http://127.0.0.1:8777/listen/source-chaconne) · [Passacaille source](http://127.0.0.1:8777/listen/source-passacaille) | At the return to D3, a high F enters at 16.59 or 16.39 s. The source is explicitly supplied to the existing upper part model. The later tempo maps differ by up to 1.09 ms in accumulated time. |
| [3.12](http://127.0.0.1:8777/listen/study312) · [left-hand turn](http://127.0.0.1:8777/listen/bass-pince) · [alternating strokes](http://127.0.0.1:8777/listen/roll-rasgueado) · [longer memory](http://127.0.0.1:8777/listen/history-line-full) · [breath](http://127.0.0.1:8777/listen/history-late-bass-breath) | The earlier 98 readings retain their exact note digests. |

These are identified pilot examples. The first complete paired repairs were seed 71102. Seed 71103 provides the requested ordering at entry and a more sustained middle grip. The before/after comparisons within a given third have identical clocks, stops and left-hand actions. Changing the written third can alter the later tempo and ornaments. The links preserve the actual takes. Editing a score and pressing Play starts ordinary generation.

## Does the figure survive?

[Requests locked before evaluation](frozen.json) · [Independent MIDI decoder checks](run.py) · [Results by request](results.json) · [Complete sounding chords](OVERLAP.md)

Four new exercises cross 2/4, 3/4, 4/4 and 6/8 with both keyboards, both written thirds and six seeds, rotating four practices. These are 96 requests on four synthetic designs. The key, meter, shape and number of statements vary together. No separate causal claim about F minor, compound meter or a particular school follows. The earlier C minor pilot remains separate.

| Test | Ordinary R027 | R027 with all destinations marked | R028 |
|---|---:|---:|---:|
| Complete reading available | 95/96 | 95/96 | 95/96 |
| Correct motion and tie at **every** arrival | 10/96 | 11/96 | **65/96** |
| Correct individual arrivals | 96/240 | 91/240 | **179/240** |
| Both full grips sound ≥80 ms each under the same tie | 75/240 | — | **150/240** |
| Every arrival meets that stronger test | 7/96 | — | **45/96** |

A pass in the original test requires the correct bass, ordered motion in the same octaves, one exact common key across the join, the correct third at one fifth of the arrival and sufficient cumulative duration for the moving voices. It permits broken chords and re-entry. The retrospective test intersects bass and all three upper keys on the same sustained contact, using the actual tempo map. The 80 ms threshold is a diagnostic. At 150 ms, passes rose from 70 to 142. No passing case was lost at either threshold. At any positive overlap one approach in D minor lost 78 ms. The separate 16-request C minor pilot rose from 0 to 12 complete lines, and all 16 played.

* **What improved.** Returns rose from 49 to 102 of 144 and arrivals before an appended finish from 23 to 53 of 72. All 24 actual terminal arrivals remained correct. Both third qualities improved on both instruments. A minor-quality fifth is an explicit request. The test does not estimate its historical frequency.
* **What moved.** The 55 selected repairs preserved 1,845 prior or left-hand assignments. Of 40 selected repairs with a written finish, 39 changed the right-hand sound at that finish. The solver conditions what follows on actual earlier playing. It preserves the written close, with no promise of identical right-hand register or articulation there.
* **What became quieter.** Nineteen of the 55 selected readings withdrew optional activity on 23 approaches. Within all 129 approaches in those 55 readings, 107 previously had more than three simultaneous or successive right-hand contacts, compared with 83 afterward. A late attack alone can be a rolled chord. These results support neither a general preference for plain playing nor a rule that half cadences should always be more florid.
* **What failed.** The F minor exercise had only 7/24 fully correct lines. Of the 30 incomplete playable requests across keys, 19 would move earlier or left-hand actions, seven required earlier fingers and four missed an arrival. They retain their original MIDI. One of these received a separate same-note fingering improvement. A B minor harpsichord request at seed 28003 failed a committed ornament check in all three arms. It remains a refusal in the checkpoint. In a [separate replay](early/README.md), withdrawing arrival movement restored it but left a broken second approach. Respecting earlier releases during projection repaired just one additional F minor reading. Neither follow-up changed R028.

## How the hands decide

[Ground planning](ground28.py) · [Hand search](hand/README.md) · [Actual integrated replay](hand/integrated.json)

The reader first obtains an ordinary validated performance. If a written bass statement or a separately supplied finish follows an exact falling semitone from 763 to the home fifth, it inspects all such boundaries. It starts at the first fault and plans the ranked arrival and a reachable continuation in the same voice-leading graph. The common key is reserved before the trained ornament proposals and physical execution. The solver tries the intact line, a targeted withdrawal and, if needed, withdrawal at the remaining approaches. A failed initial coverage check permits one additional solve with the approach keys reserved. Every proposal passes through the same player, feedback, coverage, fingering, MIDI, motion and resolution checks. The reader never splices MIDI or switches seeds.

A literal written-out phrase without that structural boundary, a plain sixth, and an incomplete figure do not activate this policy. A marked `pass` removes that destination from targeting. Earlier corrections can still change its subsequent realization. The [controls](guards.json) cover those cases, explicit versus implicit repeats, wrong thirds, tampering and concurrent calls. Median Python time on the new panel rose from 0.23 to 0.60 seconds during concurrent local testing. The slowest R028 request took 2.18 seconds. Those are diagnostic timings.

The independent fingering search checks actual occupied fingers, releases and travel at a real repeat or explicit clause. It tries a small change first, then the rest of that figure and at most one more bass. It requires at least 10 ms extra margin at a measured warning and protects following joins. Eight of 212 readings improved without changing MIDI. All eight needed only the first group of attacks. Two involved marked clauses. Five subsequent margins fell but remained above 118 ms in the new cases. A separate constructed hand exercise required the longer search. The existing tiny breath remains available on request. All five earlier waits reproduced and the new panel furnished no new wait. Margin is a mechanical model, with no human comfort judgment.

## Training and scale

The [keyboard expansion](growth/README.md) compares the same extraction rules across editions. Eligible upper roll sites grew from 173 to 5,278, a 30.5-fold increase. Explicit rolls rose from 14 to 128. Of the 114 additions, 79 came from Liszt. The broader ornament bank grew from 111,567 to 159,613 eligible hosts, with 2,005 marks or graces. The expanded fit beat the older fit in all six held Schumann groups. No earlier collection passed the full set of transfer checks. These weights remain in the study. They do not set ornament rates or roll timing in the player.

The [dance study](dance/README.md) compared written upper entries and recurrence in 34 licensed files and ran 216 native examples. The 3/4 entry contrast reversed under role and repetition controls. The source pair above demonstrates one timing choice. Changing dance names alone left the matched examples unchanged. Passacaille still maps to the unspecified practice in the inherited name parser. Automatic title-specific playing remains unresolved.

## Browser verification

[57 worker requests](worker.json) regenerated exactly from the saved settings. All 113 links retained the written score, 1,462 bass positions and 8,207 note events in the original codec, within its 2.5 ms rounding limit. The [playing page](route.json) reached the expected bass, score position and keyboard in 13 examples, including G2 on three different statements. All 36 figure controls, two looping presets and a custom organ line played. [185 direct readings and 220 bridge requests](parity.json) retained the reference outputs on the earlier panel. All [384 previously tested terminal positions](checks.json) kept their correct arrivals.

An initial sampler run failed its repeatability check. The complete parallel replay passed, followed by serial triplicates at the same thresholds. Over the first G the serial run measured the B♮ band relative to the B♭ band for 480 ms, starting 140 ms after entry. In the ordered harpsichord readings the ratios were +27.8 dB for V and −11.0 dB for v. On organ they were +41.6 and −13.1 dB. The serial median peak difference before the intervention was below 0.000001 across all 52 probes. Individual repeat deviations reached 0.000047. The [receipt](receipt.json) records the raw and median measurements separately. This checks a rendered signal, with no preference or recognition claim.

## Build and check

Use the [loopback instructions](../../dev/README.md) for the local prerequisites. R028 builds from the byte-pinned R027 archive. All aliases, including `reader.chains`, use one reader, one archive and the original worker. The project credits and [source terms](../../player/ACoRD-LICENSE.txt) continue to apply. No release or listener approval is implied.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round028
prior=local/round027/player-649a11f52f6e
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/run.py" "$prior" ordinary
.venv/bin/python -IB "$D/run.py" "$prior" marked
.venv/bin/python -IB "$D/run.py" "$player" reserved
.venv/bin/python -IB "$D/compare.py"
.venv/bin/python -IB "$D/overlap.py"
.venv/bin/python -IB "$D/early/project.py" "$player"
.venv/bin/python -IB "$D/guards.py" "$player"
.venv/bin/python -IB "$D/hand/integrated.py" "$player"
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py player "$prior" "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8777 \
    --takes "local/round028/takes-$(basename "$player")/links.json"
~~~

In a second terminal with local Chrome and the site's Puppeteer dependencies, run the checks in sequence. The [parallel sampler](parallel.json) runs 49 gesture comparisons. The [serial run](sound.json) adds the three direct comparisons of B♮ and B♭.

~~~sh
D=pretrain/round028
node "$D/links.mjs" 8777
node "$D/worker.mjs" 8777 "$D"
node pretrain/round026/route.mjs 8777 "$D"
node dev/check.mjs 8777
node dev/check.mjs 8777 --plain
node dev/check-play.mjs 8777
node dev/check-figures.mjs 8777
node pretrain/round024/sound.mjs 8777 "$D" && cp "$D/sound.json" "$D/parallel.json"
node "$D/sound.mjs" 8777 "$D"
~~~

Complete the [counted checks](CONTINUITY.md#reproduce) on 8778 before running the final receipt. It reconciles the archived live observations with the two local sessions.
