# R115 · A pickup through the repeat

[Play a quarter pickup in 2/2](http://127.0.0.1:8832/listen/source-r115-quarter), [an eighth in 6/8](http://127.0.0.1:8832/listen/source-r115-eighth), [a 3/4 opening](http://127.0.0.1:8832/listen/source-r115-triple) or [the unmarked control](http://127.0.0.1:8832/listen/source-r115-control). All four are original test phrases using the existing harpsichord. [Compare the old and new reading of the 6/8 example](../../local/round115/continuonet-r115-eighth.wav). The change is small. The first downbeat is 42 ms earlier and three positions in the ordered key list differ in pitch. The ear still has to judge the emphasis.

## What changed

The [2/2 example](takes115.py) starts with `G2*1 | C3*2 F3*1 G2*1 | C3*3`. At elapsed time zero the beat is 3, counting in quarters from zero. R114 treated both first notes as downbeats and then displaced the next preview. R115 reads 3, 0, 2, 3, 0 and then 3, 0. It adds no time. It can still adjust tempo, choose different keys and play with unequal pairs.

The [reader](upbeat115.py) takes an explicit short opening, at least one complete intervening measure and a complementary final measure as the evidence. Missing interior barlines are fine when the supplied ones agree. It does not infer an upbeat from unmarked music, an unmatched opening or conflicting resets. The [local page adapter](../../dev/upbeat.py) retains the written boundaries through figure conversion, editing, address and engraving on this checkpoint. There are no new controls. No production files changed.

A [partial pulse](joined115.py) crosses the repeat when the pickup does not fill a beat. The reader takes the end of the previous lower part and the clipped physical keys from the first performance. It can count this pulse only when the new pickup has played. Prior pulse evidence clears when the meter or opening phase changes. A phase change also changes the identity of a returned statement. A partial cut still clears the recurrent history. The separate local rhythm listener skips a leading fragment instead of coding it as an entire beat. The older weights are unchanged.

## Checks

* [Written and performed clocks](meter.json) cover 150 layouts and 2,700 slots in ten signatures, plus 12 streamed statements with 527 contacts. Re-encoding the concatenated performance independently gave the same pulse words and the same next-pulse distributions. Changing the omitted preview left the record intact. Each of three trials rejects ten altered histories including an undersized pulse list with a recomputed digest.
* The [looping page](stream.json) wrote the same upbeat after reopening the address. In both staff styles the first barline follows one note. Three precede it in the unmarked control. Two live requests retained the same phase and the latter used the history of the former. An edit that broke the complement removed the inferred pickup.
* [Four fresh browser readings](fresh.json) matched all 136 native scheduled contacts. The test also observed 45 of these entering the keyboard. [Sampler renders](sound.json) differ in the three pickup cases. The control has identical events. All [533 listening links](routes.json) resolved, including the previous 529.
* [400 regression cases](regression.json) and [185 native and 220 adapter checks](accepted.json) matched R114. The count of 222 equal in the regression file compares to the older R075 reference.

## Reproduce

Run from the repository root using the pinned local R114 parent and existing site checkout. Build with `.venv/bin/python -IB pretrain/round115/build.py`. Run `meter115.py 115` from that directory via the same Python. The playback test follows the [local server instructions](../../dev/README.md). The scripts `audio.mjs 8832 115` and `stream.mjs 8832` exercise rendering and a live continuation. [verify115.py](verify115.py) checks the archived results, hashes and a fresh rebuild.
