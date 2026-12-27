# ContinuoNet R027

[Play the instrument](http://127.0.0.1:8776/labs/continuonet/) · [R026](../round026/README.md) · [Listening ledger](takes.json) · [Verification](receipt.json) · [Study plan](PLAN.md)

**The earlier playing can change how a return is ornamented.** On one harpsichord ground, restoring older activity changes two strikes to five. On a triple-meter organ ground, it moves the activity to the opening and leaves the latter part of the bass undisturbed. The intervention with a *single* old observation made a much smaller difference.

These are selected examples from two optional experiments in one reader. Ordinary generation keeps the R026 decisions. The site, its controls, worker and released player are unchanged. Each link uses the existing score and instrument with the saved reading. Requests, seeds, settings and per-note schedules are available in the [local bank](../../local/round027/takes-player-649a11f52f6e/source.json) after generation. Editing the score and regenerating starts an ordinary performance.

## Listen

| Pair | What changes |
|---|---|
| Harpsichord [earlier activity hidden](http://127.0.0.1:8776/listen/history-line-short) · [heard](http://127.0.0.1:8776/listen/history-line-full) | **17.81 s**. Two Gs an octave apart become an opening pair followed by A, B and a return to G. The last attack falls 562 ms into this bass. All of the prior playing, both hands' earlier fingers, the clock, grips and bass part match. |
| Organ [earlier activity hidden](http://127.0.0.1:8776/listen/history-organ-short) · [heard](http://127.0.0.1:8776/listen/history-organ-full) | **25.56 s**, third statement in 3/4. The first reading adds four strikes after 948 ms. In the second, D falls through C to B near the start. The hand then sustains the harmony. |
| [Shorter opening](http://127.0.0.1:8776/listen/history-pulse-short) · [longer opening](http://127.0.0.1:8776/listen/history-pulse-full) | 11.45 s. The same three keys. The third attack moves from 155 to 246 ms. This alone can change the activity label. |
| [Hide one observation eight back](http://127.0.0.1:8776/listen/history-eight-short) · [hide sixteen back](http://127.0.0.1:8776/listen/history-sixteen-short) · [restore](http://127.0.0.1:8776/listen/history-eight-full) | **26.18 s**, 6/8. One very small timing effect. Both hidden requests give identical audio instructions. B and G arrive together, or B leads G by 26 ms with memory restored. The later realization refuses the proposed ornament. |
| Organ [unaltered](http://127.0.0.1:8776/listen/history-late-bass-plain) · [breath](http://127.0.0.1:8776/listen/history-late-bass-breath) | **3.57 s**, D minor. Two upper keys enter 35 ms later. This is a mechanical demonstration. The left hand and every release stay fixed. Similar probes in [3/4](http://127.0.0.1:8776/listen/history-rising-breath) and [6/8](http://127.0.0.1:8776/listen/history-up-breath). |
| [Original](http://127.0.0.1:8776/listen/offbeat-major-before) · [V](http://127.0.0.1:8776/listen/offbeat-major-after) · [v](http://127.0.0.1:8776/listen/offbeat-minor-after) | **6.17 s**. The earlier half-cadence study in C minor. G continues across the bass change A♭ to G. C falls to B♮ or B♭ and F goes to D. The minor destination is explicit. |
| [3.12](http://127.0.0.1:8776/listen/study312) · [bass turn](http://127.0.0.1:8776/listen/bass-pince) · [return stroke](http://127.0.0.1:8776/listen/roll-rasgueado) · [dotted opening](http://127.0.0.1:8776/listen/pulse-dotted) | The prior 82 cases remain available with their original names and note digests. |

The site's saved-take format allows one bass note after a repeated phrase. The physical return studies have two. The local packer writes out the two statements and the two-note ending on these six pages. It keeps the original generated notes and timings, subject to the usual 5 ms codec grid. A [round-trip check](links.mjs) reconciles all 1,267 played bass positions across 98 links with their source figures, durations and pitches.

## What reached the player

The [byte weights](precision/README.md) were trained on closed bass intervals in ACoRD. The recurrent update sees a binary measure of internal upper activity, written duration and pulse, and realized pace. It never sees the current target's notes. A split harmony resets the state. The model estimates a correction to the odds of activity. Applying that correction at a free entry in the ornament sampler is experimental. The score and legal hand still decide what can actually sound. The R025 logistic cue and recurrent correction never add together. Invalid settings and requests to combine studies raise an error. Protected entries keep the original reading.

The first two pairs retain the four immediately preceding activity bits, all written durations and actual tempo throughout. The earlier bits are either observed or neutralized. The listener hears identical prior notes in both. This isolates access to memory. A response to changing a *performed* old gesture is a stronger condition.

| Comparison | Evidence |
|---|---|
| [18 earlier cases](standard.json) | All proposed full-state MIDI digests matched R026. The final guard kept nine changes, three with a different central activity label. Seven proposals failed, including two newly stopped at the appended finish. Two reproduced the original. Hiding activity before the recent four altered four retained performances, including two activity changes. |
| [96 new readings](fresh.json) | Three eight-bass exercises, two instruments and 16 seeds. Every eligible distance and all five controls were run. The 293 distance tests represent 205 unique positions, since 88 positions admitted both lags. At full history, 163 kept the same MIDI, 39 offers were withheld, and three positions changed. Two changed the central activity label. Dotted 6/8 supplied 32 no-opportunity controls because the training screen does not support 1½-quarter spans. |
| [Clock counterfactual](clockcheck.json) | The final probabilities cannot predict what a complete retry will do. We replayed all 1,465 conditions. A fixed tempo map alone reproduced all 154 unexpected candidate differences across five source readings. All were blocked. On all 13 distinct sources behind the retained changes across both panels the fixed-clock neutral control kept the original MIDI and fingers. |
| [Real earlier stroke](earlier/README.md) | Changing the actual earlier grip's strikes increased the later correction in all 32 strict pairs but switched no gate. On the 512 additional draws, none of 306 lag-specific opportunities with an eligible earlier grip could switch under either value of that bit. These additional draws reuse one exercise. |
| [Travel](travel/README.md) · [integrated replay](paths.json) | Try reassigning fingers before changing timing. If none of the tested assignments gives sufficient margin at a tight first return, allow a small wait for the free upper keys. Three of 64 new cases passed, all organ, with no other contact changed. Two pilots also passed. All eight controls stayed fixed. The learned breath forecast reversed on downbeats in one held work. The explicit offer uses measured travel. |

### Results kept out of ordinary decisions

* [Bass](bass/README.md). All 49 eligible turns could be verified and all 15 negative controls declined. With both neighboring attacks known, only 19 matched written marks remained. The new ordering failed to improve clearance and reduced returning bass sustain by 32 ms. No new spontaneous left-hand ornaments.
* [Dance](styles/README.md). The second-beat carry contrast in the Bach suites weakened after matching and reversed on the external duets. Two selected Siciliano examples supported dotted timing, but one alternate reversed that result. Keep the distinction between a written cue and a recognized performance style.
* [Quantization](precision/README.md). Training through rounded byte weights improved prediction on both evaluation works but changed one retained gesture. Signed bytes rounded after fitting matched every tested full-precision choice. This compact correction occupies 464 bytes before ZIP compression and expands for floating-point scoring.
* This evidence gives no general rule that half cadences should be more florid than tonic endings. Independent corpus expansion, instrument coverage, human judgment about style and broader promotion remain open.

## Audio controls

One initial browser run passed all comparisons. On replay, a pre-change peak reached 0.000044 in the older clause studies despite identical notes. Rendering the same harpsichord take twice also produced a difference of 0.0000468 at the very sample where a comparison exceeded tolerance. The source of this small renderer variation is unresolved. For each of the 42 gesture comparisons, the final test requires exact earlier decoded attacks and truncated releases, renders each side three times, and retains the three individual prefix peaks. The samplewise median comparison must stay below 0.00001 in the prefix and exceed 0.001 after the change. Its later peak must also exceed by 100 times the largest deviation from the median among either side's repeated renders. The two earlier lift studies retain their own time windows and checks. Signal differences establish neither perceptual salience nor historical correctness.

## Use

From the unpacked player directory with the repository interpreter, the opt-in experiment is selected by the musical request. The same arguments work through the site worker. Use each condition on its own.

~~~python
import reader

cfg = dict(text='C3 D3 E3 F3 | E3 D3 C3 D3', key='C', meter='2/2',
           bpm=68, passes=3, finish='C3*4', seed=25137)
base = reader.chains(**cfg)
p = reader.chains(**cfg, repeat=dict(event=20, lag=8, state='full'))
a = reader.chains(**cfg, repeat=dict(event=20, lag=8, state='prior-muted'))
assert reader.verified27(base) == reader.verified27(a) != reader.verified27(p)
assert p['round024']['echo25']['comparison']['checks']['protected']
ledger = reader.performance(p)

q = reader.chains('D3 Bb2 | G2 A2 | C3 E3', key='Dm', meter='2/4',
                  bpm=100, finish='A2:#*2 D3*2', passes=2, timing='micro',
                  school='santamaria', instrument='organ', florid=0, seed=27316, breath=True)
assert q['round024']['wait27']['selected']
~~~

An event is a zero-based bass position in the expanded score. For a valid return use lag 8 or 16. The controls are `full`, `recent` (restart four events earlier), `timing` (neutralize all activity), `prior-muted` (retain the last four), and `cue-muted` (hide one bit). Setting `hide=True` disables the whole correction. Omitting `state` retains the prior R025 cue experiment. All comparisons are paired offline calculations. They can cost another solve. They do not imply live keyboard response.

## Verification

Build the [R026 parent](../round026/README.md#verification) and retain the pinned local materials. Reproducing the additional training and numeric tests is described in the linked studies. The resulting archive is self-contained. See the repository [source terms](../../player/SOURCES.md) and [ACoRD license](../../player/ACoRD-LICENSE.txt).

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round027
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
.venv/bin/python -IB "$D/precision/readback.py" "$player"
.venv/bin/python -IB "$D/guards.py" "$player"
.venv/bin/python -IB "$D/pathcheck.py" "$player"
.venv/bin/python -IB "$D/compare.py" "$player" standard
.venv/bin/python -IB "$D/panel.py" "$player" 5
.venv/bin/python -IB "$D/clockcheck.py" "$player"
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/check_server.py player local/round026/player-536b00dd570f "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8776 \
  --takes "local/round027/takes-$(basename "$player")/links.json"
~~~

In a second terminal, run the ordinary and debug comparisons against the same model. The [worker check](worker.json) regenerates from requests. The [sampler check](sound.json) decodes the saved takes. The [score check](route.json) follows the chosen position on the normal page. [The receipt](receipt.json) binds all three to the archive. These are local comparisons without listener votes, physical keyboard testing or public deployment.

~~~sh
D=pretrain/round027
node "$D/links.mjs" 8776
node pretrain/round025/worker.mjs 8776 "$D"
node pretrain/round024/sound.mjs 8776 "$D"
node dev/check.mjs 8776
node dev/check.mjs 8776 --plain
node dev/check-play.mjs 8776
node dev/check-figures.mjs 8776
node pretrain/round026/route.mjs 8776 "$D"
.venv/bin/python -IB "$D/receipt.py" local/round027/player-649a11f52f6e
~~~
