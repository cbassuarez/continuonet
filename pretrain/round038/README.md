# R038 · A turn after the fifth settles

[Open the local player](http://127.0.0.1:8787/labs/continuonet/) · [Plan](PLAN.md) · [Verified runs](receipt.json) · [One reader](answer38.py)

In C minor, let A♭ fall to G. Keep the upper G down. Let C fall to B♮ or B♭ and F fall to D. Only after all three notes sound together does one finger leave D for E♭ and come back. The new study trains which finger to try first. An explicit request to the ordinary reader enables the test. The checkpoint adds no controls.

## Listen

Follow the second statement to about **15.25 seconds**, when G arrives in the bass. Listen for D–E♭–D starting about 0.4 seconds later. Within each row, both performances use the same score, seed 38183, meter, registration, clock, left hand and earlier playing. Only D is divided. Each pair has exactly two additional attacks, with the old release time on the final D. The major and minor rows are separate realizations and may differ earlier.

| Keyboard and arrival | Original | With the turn | Right-hand fingers | Auxiliary at |
|---|---|---|---|---|
| Harpsichord, G major | [Plain](http://127.0.0.1:8787/listen/answer38-harpsichord-major-plain) | [Turn](http://127.0.0.1:8787/listen/answer38-harpsichord-major) | 3–4–3 | 15.646 s |
| Harpsichord, G minor | [Plain](http://127.0.0.1:8787/listen/answer38-harpsichord-minor-plain) | [Turn](http://127.0.0.1:8787/listen/answer38-harpsichord-minor) | 2–3–2 | 15.629 s |
| Organ, G major | [Plain](http://127.0.0.1:8787/listen/answer38-organ-major-plain) | [Turn](http://127.0.0.1:8787/listen/answer38-organ-major) | 3–4–3 | 15.661 s |
| Organ, G minor | [Plain](http://127.0.0.1:8787/listen/answer38-organ-minor-plain) | [Turn](http://127.0.0.1:8787/listen/answer38-organ-minor) | 3–4–3 | 15.643 s |

The organ holds G3, with D4 at the top. The harpsichord holds G4, and the identical gesture on D4 belongs to the middle part. The score and the sampler receive the same performance. The site rounds saved contacts to a 5 ms grid.

## Which choice was trained?

After an ordinary solve, the [planner](answer38.py) reads the simultaneous support, occupied fingers, span, register and time remaining. It tries an upper or lower neighbor on the third or fifth. It ranks surviving options with a logistic fit using signed byte coefficients and a floating-point scale and bias. It validates each proposed fingering against the entire performance before committing it. One proposal can succeed. A decline returns the ordinary contacts and fingers.

The ornament starts after the first fifth of the chord, at least 180 ms after both moving keys have entered and at least 32% into the bass duration. The two lifts are about 14 ms each. The neighbor lasts about 108 ms with at least 170 ms available for the return. These durations are fixed study choices. The required attack and release, exact held root, both directed voices, adjacent finger, support, projection and whole keyboard must all agree. No terminal chord, occupied line, preview or omitted position receives a new turn.

The [fit](learning/README.md) used generated exercises, with failures retained. Of 1,297 proposed routes, 571 were for fitting, 227 for calibration and 499 for internal evaluation. Whole bass designs stayed in one split. The [external study](transfer/README.md) withheld another twelve designs. Its 96 requests crossed keyboard, seed and third quality. There were 192 interior positions and 48 terminal controls. On the 99 positions where any proposal passed the timing and pitch checks, 87 had a fully verified fingering.

| Order tried on the external set | First attempt succeeds | Full validations |
|---|---:|---:|
| Lower then upper, fifth before third | 36 | 179 |
| Shuffled training outcomes | 52 | 165 |
| Free adjacent finger | 86 | 111 |
| Learned floating point | 87 | 110 |
| Learned signed byte | 87 | 110 |

The first-hit gain over the simple hand test was one position in E minor. The ranker changed 13 musical choices compared with the free-finger rule. Ten switched from the fifth to the third. The internal test also found worse probability estimates on naturally sustained roots than the simple rule. Exhausting all routes gives the same coverage under every order. Keep the learned order available for study. None of these outcomes tells us which voice a musician would choose or whether a half cadence should receive more ornament than a tonic. The [historical coverage audit](../round037/evidence/README.md) remains relevant.

## What changes in a performance?

* Omitting `answer` keeps the previous ordinary playing. `answer=15` requests the sixteenth structural position, with zero-based counting through returns. `answer={'slot':15,'rank':'fixed'}` selects the old trial order. The other orders are `float` and `byte`.
* `answer='restore'` uses the first eligible arrival where the pre-reservation player had already offered activity on a faulty join. The [replacement study](restore/README.md) found 70 marks. One still had its original seven attacks and was protected by the existing-line guard. Across 96 requests, 38 gained a turn and 58 were unchanged. Three turns repeated the earlier pitch sequence. None recovered the original timing. This is replacement activity.
* The change is made after the main solve, before the final schedule and continuation history are committed. It refreshes attack hearing, voice paths, finger motion, beat records, tuning and measured history. It does not resample later decisions in the same solve. [Continuation checks](transport.json) compare full schedules, previews, the site's bare bass projection, an open 16-position history, the next call and damaged evidence.
* [Independent checks](guard/README.md) recovered all 42 of 76 earlier feasible positions and rejected all 1,368 deliberate corruptions. The [fresh replay](transfer/player-16c2763d2d43.json) matched every predicted route, note and assignment in 336 calls. Each intervention starts from the ordinary reading. All 48 terminals stayed plain. Thirteen ordinary performances still had at least one faulty join and were ineligible throughout. A [separate tuning regression](transfer/TUNING.md) exercises a previously absent C4.

## Verification and scope

The research archive is `16c2763d2d43`. [Ordinary replay](accepted.json) matches 185 direct cases and 220 bridge cases at their previously delivered seeds. The [strict retry test](parity.json) retains the known change since R034. The descending tetrachord already succeeds at seed 71302, where the earlier reference retried at 71303. [Worker replay](worker.json) checks 75 requests through the existing browser worker. All 162 earlier [listening addresses](routes.json) survive. Eleven R037 performances are archived diagnostics, including isolated tests. The site and released archive are untouched.

## Reproduce

Use the R036 archive and local study ledgers. The linked training, guard, transfer and replacement reports give the independent command sequences for those studies. Use the repository's Python environment from the root.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round038
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/transport.py" "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# The original retry comparison exits 1 on the documented seed difference.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round034/accepted.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8787 --player "$player" \
  --takes "local/round038/takes-$(basename "$player")/links.json"
~~~

Run the browser checks serially in another terminal.

~~~sh
D=pretrain/round038
player=local/round038/player-16c2763d2d43
node pretrain/round028/worker.mjs 8787 "$D"
node "$D/routes.mjs" 8787
node dev/check.mjs 8787
node dev/check.mjs 8787 --plain
node dev/check-figures.mjs 8787
node dev/check-play.mjs 8787
node pretrain/round028/sound.mjs 8787 "$D"
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~
