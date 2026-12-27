# ContinuoNet R030

[Play the checkpoint](http://127.0.0.1:8780/labs/continuonet/) · [Previous checkpoint](http://127.0.0.1:8779/labs/continuonet/) · [Plan](PLAN.md) · [Results](results.json) · [Verification](receipt.json)

**One different stroke can change the ornament the player chooses eight or sixteen chords later.** Six matched examples passed the hand, key, score and sampler tests. The player uses the same incoming fingers, intervening attacks and releases, bass tempo, registration and draw in each comparison. Muting the one old activity observation erases the later difference. This shows a causal effect in this model. It does not establish a customary treatment for historical players.

The ordinary reader now carries measured history, even across worker calls, and protects a written seventh after an unrelated score edit. The recurrence is used in the controlled listening studies. Automatic ornament selection from that longer history remains off in ordinary Play. Every instrument, practice, history condition and ordinary request uses one archive and one reader. There is no extra public control.

## Listen

Start both links in a row from the beginning. A and B have the same written score. The old gesture changes in the second bass position. Listen for what happens at the next time indicated. Seconds are measured from the first bass attack.

| Distance and instrument | Matched readings | What to listen for |
|---|---|---|
| **Eight, harpsichord** | [A](http://127.0.0.1:8780/listen/earlier-8-rise-harpsichord-320051-plain) · [B](http://127.0.0.1:8780/listen/earlier-8-rise-harpsichord-320051-stroke) | At 1.42 s, the higher C enters 59 or 194 ms after the bass. At **10.16 s**, B adds A5–B♭5–C6 and returns to G5. Same left hand and final grip. |
| **Sixteen, harpsichord** | [A](http://127.0.0.1:8780/listen/earlier-16-neighbor-harpsichord-320030-plain) · [B](http://127.0.0.1:8780/listen/earlier-16-neighbor-harpsichord-320030-stroke) | A passing figure enters at 1.02 s. After 82 intervening contacts, listen at **15.80 s** for E4–D4–E4–D4–C4–D4 above the B bass. |
| Eight, harpsichord | [A](http://127.0.0.1:8780/listen/earlier-8-arc-harpsichord-320060-plain) · [B](http://127.0.0.1:8780/listen/earlier-8-arc-harpsichord-320060-stroke) | At 8.70 s the F5 in B leads into a descent to A4. |
| Sixteen, harpsichord | [A](http://127.0.0.1:8780/listen/earlier-16-rise-harpsichord-320030-plain) · [B](http://127.0.0.1:8780/listen/earlier-16-rise-harpsichord-320030-stroke) | At 18.71 s listen for the lower D5–C5 alternation. |
| Eight, organ | [A](http://127.0.0.1:8780/listen/earlier-8-rise-organ-320085-plain) · [B](http://127.0.0.1:8780/listen/earlier-8-rise-organ-320085-stroke) | At 9.92 s a single upper E♭5 attack gives way to six alternating F5 and E♭5 attacks. |
| Eight, organ | [A](http://127.0.0.1:8780/listen/earlier-8-neighbor-organ-320053-plain) · [B](http://127.0.0.1:8780/listen/earlier-8-neighbor-organ-320053-stroke) | At 8.25 s both readings move. The new gesture sits higher and has one fewer upper attack. |

In the first pair the earlier difference has the same two pitches. This is a timing change large enough to change which attacks fall inside the measured interval. In all six the music **after** the target can develop differently. In four, later left-hand assignments also differ. Five have a different final hand record. The [sampler comparison](listen/README.md) isolates each of the two windows and measures three renders per condition. The **12 saved links** also passed [ordinary playback through the target](route.json).

[Ordered A♭ to G major](http://127.0.0.1:8780/listen/ground-ordered-major-after) · [G minor](http://127.0.0.1:8780/listen/ground-ordered-minor-after) · [Organ through three statements](http://127.0.0.1:8780/listen/continued-organ-minor) · [3.12](http://127.0.0.1:8780/listen/study312) · [Left hand](http://127.0.0.1:8780/listen/bass-pince) · [Alternating strokes](http://127.0.0.1:8780/listen/roll-rasgueado)

## How often did it happen?

The [source screen](cues/README.md) froze eight original lines and 96 instrument/seed readings. Only 17 sources across four lines could change one activity bit with a real stroke while preserving the rest of the source. The [earlier 32 strict comparisons](../round027/earlier/README.md) used only 16 distinct draws. [An exact common-noise calculation](power/README.md) puts the probability of any switch in that earlier experiment at 17% under fresh draws at those gates.

For each of the four eligible lines on each keyboard the first strict cue in frozen order starts both tests. The intervening rounds and the target get their own seeds. The same 96 target seeds recur across lines, keyboards and distances. These are repeated trials, not independent historical examples.

| Target jobs in the [screen](stream.py) | Eight back | Sixteen back |
|---|---:|---:|
| Requested | 768 | 768 |
| Source unavailable | 5 | 5 |
| No eligible free decision | 422 | 425 |
| Same winner under both histories | 334 | 332 |
| Possible different winner | 7 | 6 |
| [Verified different interior pitch](realize.py) | **4** | **2** |

[Accounting for shared draws](power/POST.md) gives 11.22 expected winners changing in the 679 eligible rows, with 13 observed. The six sounding contrasts use five distinct target seeds. Both sixteen-step examples share seed 320030. These counts describe the measured gates with the observed logits held fixed.

Every switched draw was replayed in the actual reader at the matched clock. Five were withheld because the return would change a pause or an earlier commitment. Two produced no distinct new interior pitch. No listener preference is inferred. The [first screen](inputs.sha256) assumed that an ornament decision always produces an ornament. The subsequent family draw can still choose plain. The [correction](screen.patch) preserves this case. All jobs were rerun with the [same inputs and corrected assertion](screen.sha256).

* **Controls.** Each accepted contrast was erased separately by muting just that cue, muting earlier activity, retaining the most recent four positions only, or keeping timing alone. Six additional controls compare two distinct real strokes with the same activity bit. Each gave identical later MIDI and fingering. The [guard checks](guards.json) include 15 concurrent readings and 16 refused invalid instructions or traces.
* **Mechanism.** [measured30.py](measured30.py) extracts only closed intervals from the clipped contact ledger, carries at most 16 and observes the first new interval before making the studied decision. Silent or split harmonies interrupt the history. It compares meter, position, bass, pitch spelling, signature, role, duration, beat and figure requirements. The original signed-byte [R027 weights](../round027/precision/README.md) supply one unamplified logit correction at the existing free entry gate. No extra training or musical switch in the UI is used.
* **Evidence boundary.** Exact uninterrupted returns matching the earlier bass, meter, beat, figures and duration were absent from the two held ACoRD works at both distances. No estimate of a historical musician's preference follows from these generated exercises. Further work needs independent written returns and controlled listening.

## What ordinary Play gains

[R029](../round029/README.md) gave subsequent jobs the physical state and precise outstanding resolutions of the preceding hand. R030 kept the complete notes, clocks, earlier assignments and exchanges of all [431 accepted jobs](continuity.json), including 287 joins and 238 promised destinations. It retained the one unavailable source in 432 requests.

A rest or bare-bass instruction could previously switch off the seventh check for a complete worker request. [The repair](edits/README.md) examines each sounding pair separately. It fixed all five failures on two seeds. The 84 accepted jobs kept their physical witnesses, and ten requests still declined. Partial edits which break a required tie can be refused. No direction changes the entire player.

The [open and counted browser runs](live.json) passed 49 bass positions and 279 actual scheduled contacts including a requested last round. The normal interface and diagnostics share the original worker. The tests exercise browser audio signal and score follow. They cannot establish human acceptance.

## Sampler repeatability

The [first](first-sampler.json) and [isolated](noise.json) runs of the earlier sampler panel each passed 51 of 52 gesture comparisons. On the old history-pulse comparison, 83 scheduled contacts matched through the prefix. Both runs exceeded the 0.00001 peak limit at frame 341342, well before the 11.455 s change. The discrepancy was about 0.0000468 in both runs.

I then [rendered each side 16 times](listen/repeat.json) with separate offline contexts in the order ABBA BAAB repeated four times. Five of 16 direct pairs exceeded the limit, as did six of 15 consecutive A replays and four of 15 B replays. The same maximum occurred on identical input. The samplewise medians differed by at most 0.000000477 before the change and by 0.5954 afterwards. This passes the original limits on the balanced medians. Individual renders remain variable. The browser mechanism is unresolved.

The [combined report](sound.json) uses the isolated run with just this comparison replaced by the balanced result. It embeds both original rows. The [six new memory comparisons](listen/results.json) passed separately without retesting.

## Reproduce

Use the local R029 parent, Python 3.14 with NumPy, the site's sibling checkout and the pinned runtime described in [the lab instructions](../../dev/README.md). The screen reads the two earlier cue files in this directory. See [cue generation](cues/README.md), [projection audit](edits/README.md) and [power calculations](power/README.md) for their independent rebuilds.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round030
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/stream.py"
.venv/bin/python -IB "$D/auditions.py" "$player"
.venv/bin/python -IB "$D/realize.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -IB "$D/continuity.py" "$player"
.venv/bin/python -IB "$D/guards.py" "$player"
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --port 8780 --whole --player "$player" \
  --takes "local/round030/takes-$(basename "$player")/links.json"
~~~

In another terminal with the same D and player, run these in sequence. The live test chooses fresh seeds. Its full capture stays under local.

~~~sh
node "$D/links.mjs" 8780
node "$D/listen/check.mjs" 8780
node "$D/listen/route.mjs" 8780
node pretrain/round029/live.mjs 8780 r030-live
cp local/round029/r030-live.json local/round030/live.json
.venv/bin/python -IB pretrain/round029/clock29.py "$player"
node dev/check-play.mjs 8780
node dev/check.mjs 8780
node dev/check.mjs 8780 --plain
node dev/check-figures.mjs 8780
node pretrain/round028/worker.mjs 8780 "$D"
node "$D/listen/repeat.mjs" 8780
.venv/bin/python -IB "$D/receipt.py" "$player"
~~~

The repeated comparison reads the two saved full panels. To run the full triplicate test again without overwriting either panel, use a separate directory. A failed gesture comparison exits nonzero after writing all measurements to `noise.json`. A passing run writes `sound.json`.

~~~sh
panel=$(mktemp -d local/round030/panel.XXXXXX)
cp "$D/takes.json" "$panel/"
node pretrain/round028/sound.mjs 8780 "$panel"
~~~

For a native paired replay, use the exact request arrays from the generated local file `takes-player-aaf652a923e2/source.json` under `local/round030`. Each call goes through `reader.chains`. Supply the previous winner's `round024.join29.after` in the next request's `continuation.after`. The last request identifies the measured position, lag and history condition. All offsets are zero-based. The player retains its original reading when the selected site cannot be verified.
