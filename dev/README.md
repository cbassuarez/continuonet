# ContinuoNet on loopback

[Open R115](http://127.0.0.1:8832/labs/continuonet/) for the ordinary player or [its diagnostics](http://127.0.0.1:8832/debug/) for development. Both load the same archive through the site's original WebAssembly worker. The [local transport](sequence.py) sends the hand from the winning request, its projected notes and the next cut to the same reader. The page hosts no musical policy. There is no native endpoint on this port. The [model instructions](../pretrain/round115/README.md) also work without a browser.

## Run the research model

With the existing local archives and saved performances, use the following command from the repository root.

~~~sh
.venv/bin/python -B dev/serve.py --whole --port 8832 \
  --player local/round115/player-bf8c2b1df795 --takes local/round115/links.json
~~~

[Hear the pickup](../pretrain/round115/README.md) on 8832. This checkpoint includes 533 links. [R114](../pretrain/round114/README.md) on 8831 has 529. [R110](../pretrain/round110/README.md) on 8829 has 519.

[Hear the opening](../pretrain/round095/README.md) on 8825. This checkpoint includes 500 links. The [earlier turn](../pretrain/round093/README.md) on 8824 has 488. [R089](../pretrain/round089/README.md) on 8823 has 480.

[Hear a brush reverse twice inside a roll](../pretrain/round069/README.md) on 8818. The archive includes 430 links.

[Hear the closing fingers under a held key](../pretrain/round068/README.md) on 8817. The archive includes 423 links.

[Hear the endings after a retained seventh](../pretrain/round067/README.md) on 8816. The archive includes 416 links.

[Compare overlapping releases](../pretrain/round066/README.md) on 8815. All 409 stored examples use the same browser instrument.

[Compare joined attacks at a change of bass](../pretrain/round065/README.md) on 8814. All 402 stored examples use the same browser instrument.

[Compare turns in a continuous roll](../pretrain/round064/README.md) on 8813. All 395 stored examples use the ordinary instrument.

[Play the continuous roll](../pretrain/round063/README.md) on 8811. The [grouped strokes](../pretrain/round062/README.md) and [elapsed timing](../pretrain/round063/sweep/README.md) run through the same reader in ordinary Play and in requested figures. All 386 saved routes use the original site UI.

[Follow a figure across the bar](../pretrain/round055/LISTEN.md) on 8804. R055 preserves all 319 R054 addresses and adds seven more. [R054](../pretrain/round054/README.md) on 8803 introduces long rolls and the recorded ending fit. The original UI and the released site are unchanged.

[Hear three cadence decisions](../pretrain/round053/README.md#listen) on 8802. All 298 saved listening addresses work here. The [performed memory pairs](../pretrain/round053/voices/README.md) use four additional direct score links. This is an internal candidate with the full recursive source inventory. The local release comparison and public site remain unchanged.

[Compare ordinary roll timing](../pretrain/round052/README.md#listen) on 8801. [Hear shorter and longer ground returns](../pretrain/round051/README.md#listen) on 8800.

[Hear the matched dance pairs](../pretrain/round050/README.md#listen) on 8799. This snapshot forwards the internal genre and retains an explicit single-pass ending. All 280 links work on the ordinary page.

[Hear six rising rolls](../pretrain/round049/README.md#listen) on 8798. [Compare seven upper gestures](../pretrain/round048/README.md#listen) on 8797. All 276 listening addresses work on 8798. The ordinary and diagnostic pages load the same reader.

[Hear the four bass-turn comparisons](../pretrain/round047/README.md#listen) on 8796. All 242 earlier links and the eight new ones use the ordinary player. The explicit pincé is requested in the reader. The ordinary controls and public site are unchanged.

[Compare the preparation](../pretrain/round046/README.md#listen) on 8795. [Hear the six finger studies](../pretrain/round045/README.md#listen) on 8794. Every reading uses the same model entry point.

[Compare the move into the tonic](../pretrain/round044/README.md#listen) on 8793. [The earlier reservation](../pretrain/round043/README.md#listen) on 8792 shows the cost of keeping a seventh. [The longer memory study](../pretrain/round042/README.md#listen) on 8791 changes one gesture eight or sixteen bass positions earlier.

[Hear the recovered figures](../pretrain/round041/README.md#listen) on 8790. The [R040 comparison](../pretrain/round040/README.md) on 8789 keeps the original timing test. R041 enforces both contact minima and records the observed part in memory.

[Listen to the longer hold](../pretrain/round039/README.md#listen) on 8788. The hand can decide to keep one already sounding key through a later harmonic change while the complete score is still being planned. [The previous player](http://127.0.0.1:8787/labs/continuonet/) has the [trained finger choice](../pretrain/round038/README.md#listen) without the new hold. Both use the ordinary page. The saved examples retain their original notes. A new realization starts from the written input.

For a fresh build, construct the R036 parent below, follow the [R037 study](../pretrain/round037/README.md#reproduce) for its historical comparison files, then the [R038](../pretrain/round038/README.md#reproduce), [R039](../pretrain/round039/README.md#reproduce), [R040](../pretrain/round040/README.md#reproduce), [R041](../pretrain/round041/README.md#reproduce), [R042](../pretrain/round042/README.md#reproduce), [R043](../pretrain/round043/README.md#reproduce), [R044](../pretrain/round044/README.md#reproduce), [R045](../pretrain/round045/README.md#reproduce), [R046](../pretrain/round046/README.md#reproduce), [R047](../pretrain/round047/README.md#reproduce), [R048](../pretrain/round048/README.md#reproduce), [R049](../pretrain/round049/README.md#reproduce), [R050](../pretrain/round050/README.md#reproduce), [R051](../pretrain/round051/README.md#reproduce), [R052](../pretrain/round052/README.md#reproduce), [R053](../pretrain/round053/README.md#reproduce), [R054](../pretrain/round054/README.md#reproduce) and [R055](../pretrain/round055/README.md#reproduce) commands. Stop before the server command for any intermediate model you do not want to serve.

## Build the R036 parent

Use the repository's Python 3.14 environment with NumPy and the local R021 parent. Skip the first build with an existing sealed R022. Supply `--site PATH` and set `CONTINUONET_SITE` if the site is outside its usual sibling checkout. With a warm runtime cache omit `--fetch-runtime`.

~~~sh
.venv/bin/python -B pretrain/round022/build.py
trial=$(.venv/bin/python -B pretrain/round023/build.py)
.venv/bin/python -B pretrain/round024/build.py
.venv/bin/python -B pretrain/round025/build.py
.venv/bin/python -B pretrain/round026/build.py
.venv/bin/python -B pretrain/round027/build.py
.venv/bin/python -B pretrain/round028/build.py
.venv/bin/python -B pretrain/round029/build.py
D=pretrain/round030
player=$(.venv/bin/python -B "$D/build.py")
.venv/bin/python -IB "$D/stream.py"
.venv/bin/python -IB "$D/auditions.py" "$player"
.venv/bin/python -IB "$D/realize.py" "$player"
.venv/bin/python -IB pretrain/round031/build.py
.venv/bin/python -IB pretrain/round033/build.py
.venv/bin/python -IB pretrain/round034/build.py
.venv/bin/python -IB pretrain/round035/examples.py
D=pretrain/round036
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/auditions.py" "$player"
node pretrain/round024/pack.mjs "$player"
.venv/bin/python -B dev/serve.py --player "$player" --port 8785 --whole --fetch-runtime \
  --takes "local/round036/takes-$(basename "$player")/links.json"
~~~

With `--whole`, counted scores of at most 32 bass positions including the ending reach the player together. Large and open-ended scores carry verified key, finger, voice and activity history through the same reader. An unplayable continuation cannot silently repeat the opening. [The hand tests](../pretrain/round029/README.md) cover separate worker calls and [the earlier-stroke study](../pretrain/round030/README.md) covers the measured history. Historical comparisons remain available on [8777](http://127.0.0.1:8777/labs/continuonet/) for R028's original scheduling, [8778](http://127.0.0.1:8778/labs/continuonet/) for R028 whole scores and [8779](http://127.0.0.1:8779/labs/continuonet/) for R029. [R030](http://127.0.0.1:8780/labs/continuonet/) preserves the first measured-history build. [R031](http://127.0.0.1:8781/labs/continuonet/) adds the projected bass turn. [R033](http://127.0.0.1:8782/labs/continuonet/) adds the second-attack study. R032 measured the sound of the instrument without changing the reader.

Generating takes and passing `--takes` are optional. They supply [151 performances](../pretrain/round036/README.md#listen) using the site's existing share format. The R030 pairs require the local screen outputs. See the [reproduction commands](../pretrain/round036/README.md#reproduce) for a clean build. The snapshot refuses takes belonging to another checkpoint. Each `/listen/` link opens a saved performance. Editing the score and generating again uses the ordinary player. The research controls for hiding a memory or asking for a particular physical gesture live in Python.

All servers bind only to 127.0.0.1 and take a snapshot at startup. Reload after switching checkpoints. The ordinary page preserves the production layout, staff, editor and audio clock. Local copies omit the service worker and remote preconnect, keep links on loopback and support a fixed one-pass seed in the URL. The development checkout leaves the site and released player alone. The lab caches six runtime files checked by SHA-256 in `local/checkpoint/runtime`.

## Historical comparisons

Run a separate command per terminal. [R027](http://127.0.0.1:8776/labs/continuonet/), [R026](http://127.0.0.1:8775/labs/continuonet/), [R025](http://127.0.0.1:8774/labs/continuonet/), [R024](http://127.0.0.1:8773/labs/continuonet/) and [R023](http://127.0.0.1:8769/labs/continuonet/) are earlier single-reader checkpoints. An explicitly selected native checkpoint is for historical reproduction. Its supported domain is unedited Mixed, Florid harpsichord. It will report an unsupported request or declined reading directly. Use **8785** for current scores. Earlier captured test panels under `local/round022` contain settings from a superseded adapter. R023 through R036 reuse the scores and perform every request afresh.

~~~sh
.venv/bin/python -B dev/serve.py --port 8765 --player player
.venv/bin/python -B dev/serve.py --port 8766 --native --player local/pretrain/round-021/trial
.venv/bin/python -B dev/serve.py --port 8767 --native --player local/round022/player-a950d858826f
.venv/bin/python -B dev/serve.py --port 8769 --player local/round023/player-50e43788b5e3
~~~

[8765](http://127.0.0.1:8765/labs/continuonet/) is the browser reference. Its checked release matched all 191 members and the full ZIP digest. [8766](http://127.0.0.1:8766/labs/continuonet/) is R021. [8767](http://127.0.0.1:8767/labs/continuonet/) is R022. The [R022 debug page](http://127.0.0.1:8767/debug/) adds local study controls and hand diagnostics. Historical native jobs use a frozen trusted bridge with up to two simultaneous jobs, 25 seconds per job and 256 expanded figure positions.

## Historical matched studies

| Open with the usual controls | What to follow |
| --- | --- |
| [Original](http://127.0.0.1:8767/labs/continuonet/?example=major&study=reference) · [Major third](http://127.0.0.1:8767/labs/continuonet/?example=major) · [Minor third](http://127.0.0.1:8767/labs/continuonet/?example=minor) | Over A♭ the changed approach ornaments F and leaves C free to fall. The common G stays down. G is the landing bass. |
| [Near](http://127.0.0.1:8767/labs/continuonet/?example=travel&study=near) · [Lower register](http://127.0.0.1:8767/labs/continuonet/?example=travel&study=shift) · [Two keys](http://127.0.0.1:8767/labs/continuonet/?example=travel&study=thin) | The new clause begins on the fifth bass. Compare the two lower landings at the same gap. |
| [Up](http://127.0.0.1:8767/labs/continuonet/?example=roll&study=up) · [Down](http://127.0.0.1:8767/labs/continuonet/?example=roll&study=down) · [Return stroke](http://127.0.0.1:8767/labs/continuonet/?example=roll&study=rasgueado) | The first three upper attacks of a C chord. These are explicit gestures. |
| [6/8](http://127.0.0.1:8767/debug/?example=six) | The hand display follows the audio clock. Look for the second dotted-quarter pulse and the approach to the ending. |

The optional `seed` query fixes the starting seed only for one-pass playback. The score's fragment seed controls character. The site can retry a failed starting seed. An edited fragment wins over the example query. To mark a join use a one-based bass number, for example `?example=travel&study=cross&join=5`. The [model notes](../pretrain/round022/README.md) explain what each trial measures.

## Listen to R037

[The later turn study](../pretrain/round037/README.md#listen) adds eleven saved readings on [8786](http://127.0.0.1:8786/labs/continuonet/). Its model, worker and page match 8785. Use [the study commands](../pretrain/round037/README.md#reproduce) to rebuild all 162 links.

## Verify R036

[Reproduce the one-chord preparation](../pretrain/round036/README.md#reproduce) and the [streaming checks](../pretrain/round036/continuity/README.md). The preparation is part of ordinary complete-score generation. Continuation calls retain their existing hand and lookahead rules.

## Listen to R035

[The preparation study](../pretrain/round035/README.md#listen) adds eight F-minor examples on [8784](http://127.0.0.1:8784/labs/continuonet/). The model and interface match 8783. The additional performances come from the offline planning experiment. [Run the comparisons](../pretrain/round035/README.md#reproduce).

## Verify R034

[Reproduce held-key checks and browser comparisons](../pretrain/round034/README.md#reproduce). One formerly declined seed now plays directly. Keep the retry result separate from the exact replay of the old winning seeds.

## Verify R033

[Reproduce the dance studies](../pretrain/round033/README.md#reproduce). The title control is explicit. The two fixed and two adaptive pairs are also in R034.

## Verify R031

[Verification commands](../pretrain/round031/README.md#reproduce) cover the cadence and projected schedule checks, earlier gesture controls, native replay, worker, sampler, ordinary player and diagnostic page.

## Verify R030

[Reproduce the memory experiments](../pretrain/round030/README.md#reproduce) on the R030 archive.

## Verify R028

[Build and check R028](../pretrain/round028/README.md#build-and-check) covers written returns, sounding chords, fingering, the original worker and sampler comparisons.

## Verify R027

[Build and comparison commands](../pretrain/round027/README.md#verification) include the archive, byte weights, physical movement, final notes and both browser routes.

## Verify R026

[Build and comparison commands](../pretrain/round026/README.md#verification) include both kinds of arrival, the return on the second statement and the ordinary worker.

## Verify R025

[Reproduction and browser checks](../pretrain/round025/README.md#verification) cover fresh generation, the saved-take codec, playback, the figure palette and the model archive.

## Verify R024

The [checkpoint report](../pretrain/round024/README.md#verification) lists the direct tests and the browser commands, including the final comparison of MIDI hashes across Python and the site worker.

## Verify R023

Use the model tests in the [acceptance report](../pretrain/round023/validation/RESULTS.md) first. For the browser checks use Node, Chrome and the site's `puppeteer-core`. Set `CHROME_PATH` and `CONTINUONET_SITE` to override defaults.

~~~sh
.venv/bin/python -B dev/check_server.py player "$trial"
node dev/check.mjs 8769
node dev/check-play.mjs 8769
~~~

The tests start isolated headless browsers. They check staff pitches, playback, sample signal, alterations, moving highlights, pause and the last round. Evidence is grouped by server identity in `local/checkpoint` and `local/round022/play`. They leave system volume unchanged. Browser output alone cannot establish listening preference or physical playability.
