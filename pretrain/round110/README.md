# R110 · Divide the same part a different way

[Play](http://127.0.0.1:8829/labs/continuonet/) · [Plan](PLAN.md) · [Reader](build.py) · [Archive](../../local/round110/player-c2590e2b829f.zip) · [Checks](receipt.json)

The R108 forecast now influences measured upper divisions in the shared player. If there are two close options, the last two pulses, the corresponding pulse a bar ago and recurrent state can help decide between them. [The prefix](prefix110.py) contains the printed bass at this point and a record of completed upper contacts. An open reading can carry the last eight complete bars into another request with the same meter. A partial bar at the cut clears this history. The player stores neither a future upper note nor a second set of style weights.

[Selection](divide110.py) keeps the moving voice, initial note, destination and binding of the first choice. It uses the original random draw and offers a bounded adjustment from the estimated odds of the first pulse grouping. A rejected alternative leaves the original available. The decision comes after the division gate. Tremblements, free rolls and final gestures retain their clocks. This is an editorial use of the fitted forecast.

## Listen

R107 comes first in each pair. The [single-pass search](requests110.py) found six changes in 174 additional readings, of which four are shown here. The search illustrates the behavior and is separate from the fixed panels.

| Earlier and current sound | Complete current reading | Listen for |
|---|---|---|
| [Compound](../../local/round110/continuonet-r110-compound.wav) | [12/8](http://127.0.0.1:8829/listen/source-r110-compound) | A little space opens before the same figure moves. |
| [Triple](../../local/round110/continuonet-r110-triple.wav) | [3/4](http://127.0.0.1:8829/listen/source-r110-triple) | The descent starts closer together and waits on F. |
| [Shorter line](../../local/round110/continuonet-r110-breathing.wav) | [4/4](http://127.0.0.1:8829/listen/source-r110-breathing) | Two attacks drop out of the moving line. |
| [Thirds](../../local/round110/continuonet-r110-thirds.wav) | [12/8](http://127.0.0.1:8829/listen/source-r110-thirds) | An opening group of four becomes three. |

The [E-flat minor example](../../local/round110/continuonet-r110-approach.wav) is a later consequence of changing the opening. An inner turn migrates from the first tonic arrival to its approach. The upper grips, bass attacks and cadential target stay put. This two-pass native reading uses the same browser sampler. The site has no E-flat minor key selector.

## Extent and limits

* [Decisions](decisions.json). Seven of the 144 matched air requests changed. All seven intended groupings reached the MIDI and five retained the original notes. On the 32 fresh stock requests a single final division had a close alternative and its rhythm stayed the same. The intervention is too late to establish a whole variation or a dance character.
* Six of the seven changes influenced the later tempo map and two affected bass releases. All bass attacks and grips survived. Of the 16 cadences in these readings, seven had some contact change and one changed the pitch counts. The E-flat example above is that case. The result gives no evidence of musical preference.
* [Precision](../round108/README.md). The eight-bit matrix payload adds 8,320 learned slots to the R104 inventory of 36,244. Both archives at R106 and R107 intervened without new coefficients. The resulting 44,564 use that inventory's convention, which counts alternate fits. The matrices are decoded to float32. The full-precision and compressed passes matched MIDI and physical assignments on all 176 cases. None of 732 close decisions including retries changed under compression. Replacing recurrent state alone changed three votes, and dropping all prior upper information changed 24. These counts include rejected proposals.
* [Causal audit](causal.json). Forecasts and training batch calculations agreed to within 0.0000002 across 200 pulses. Deleting the future did not affect the 66 measured cuts. All 64 malformed history or output edits failed verification. [Sixteen-chord memory](history.json) remained intact.
* [Sections](sections.json). All 73 sustained rolls out of 364 requests matched the previous MIDI, including 18 passages around occupied fingers. Eight non-rolling performances changed. The lower-intensity change was at 0.5. [Regression](regression.json) retained 403 holds and 220 marks in 400 requests. [Playback acceptance](accepted.json) covered 185 native and 220 adapter requests.
* [Fresh Play](fresh.json) matched all 249 scheduled notes in the five fixed single-pass examples. The probe checked 31 selected attacks and lifts at the actual keyboard interface. [Sound](sound.json) verifies the audible local difference by substituting just the upper attacks over the affected span. [Routes](routes.json) covers 519 saved links. No production files changed.

## Reproduce

Use single-thread repository Python and `-IB`. Run `build.py` first. With the R108 fit and R109 controls present, use `capture110.py 110 common byte`, then `110 common float` and `107 common old`. Repeat for `fresh`. Run `report110.py` and `causal110.py 110`. Run the four R107 hand panels, the R106 summary and history, and both R078 checks for 110. For playback, run `requests110.py` and `takes110.py` with 107 and 110 in separate processes. Use the R024 packer, R093 links, the whole-score dev server, `audio.mjs` and the R093 routes and fresh checks. Finally `verify110.py` rebuilds the archive, checks both controls and verifies the files on disk.
