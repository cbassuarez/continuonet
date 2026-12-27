# R049 fresh rise timing and retained hand

```sh
.venv/bin/python -IB pretrain/round049/guard/test49.py local/round049/player-cc01b511a8f3
```

The script verifies the zip and extracted manifest, then imports the pinned [R048 guard helpers](../../round048/guard/check.py) without writing into that folder. It compares a separate untreated baseline with each requested timing, checks every decoded MIDI key against the native event table, action rows and performance ledger, and independently integrates tempo changes. The complete [result](cc01b511a8f3.json) contains hashes and measured errors. This is native score and performance evidence. It does not test a screen renderer, waveform, listener perception or stylistic preference.

## What changed on R030 arc event 1

The target is the second and third onset relative to the unchanged first key. Reconstruct the seeded draw from the sealed 12-cell law or use the R025 even width. The errors below measure tick rounding in milliseconds. RMS is over the two onset offsets, without including the fixed first key.

| BPM | Request | First after cue | Gap 1 | Gap 2 | RMS | Largest absolute error |
|---|---|---:|---:|---:|---:|---:|
| 68 | rise, cell 9 | 20.769 | 60.420 | 101.958 | 0.236 | 0.331 |
| 68 | even | 20.769 | 62.308 | 63.252 | 0.311 | 0.323 |
| 48 | rise, cell 9 | 25.693 | 59.500 | 102.772 | 0.419 | 0.589 |
| 48 | even | 25.693 | 62.204 | 63.556 | 0.464 | 0.499 |

At 68 BPM the second key enters 1.888 ms earlier in rise and the third enters 36.818 ms later. The activity detector opens at 181.259 ms on this 906.293 ms interval. The final onset in rise crosses it at 183.147 ms. Even ends its spread at 146.329 ms. At 48 BPM both final onsets precede the activity window. Neither reading changes the written slots, bass, first upper attack, releases, assignments or neighboring notes.

## Guard coverage

- Of 27 exposed configurations per mode, 8 played and 19 declined with the exact untreated MIDI and hand. The eight successes use one draw, one exercise and just two distinct MIDI files per mode. Repeated-request RMS was 0.266 ms for rise and 0.334 ms for even. These numbers describe timing accuracy on the fixtures.
- Each mode played standalone, with an empty token request, and through a cut after the event. Either prior stroke allowed either incoming one. An identity projection and an unrelated earlier rest both worked. A preview-only target, target silence, dropped later attacks and even a one-tick shortening of the last release all left the original handoff intact. In each mode, one of the seven successful token cases changed the 120 ms posture. Six changed the target activity observation under rise and none did under even.
- The faster arc readings hit an outgoing tie or committed line first. The R024 short harpsichord example reached the first-key gate at 451.408 ms and failed the opening check at 448.184 ms. An isolated three-key planner test rejected 449.999 ms and allowed 450.000 and 450.001 ms in both modes. In a separate 0.5 ms per tick unit check each last attack just below 240 ms passed planning and one tick later failed. These predicate checks precede full physical acceptance.
- Organ and held-key controls declined. Sixteen additional error and interruption checks per mode covered mixed studies, stale history, edits to the measured law or event table, invalid event and cut types, foreign timing options and projected-candidate cancellation. Uninterrupted replay matched both the complete evidence and the scheduled hand.
