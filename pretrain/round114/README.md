# R114 · Keeping the line through a variation

[Open the player](http://127.0.0.1:8831/labs/continuonet/) · [Earlier R110](http://127.0.0.1:8829/labs/continuonet/) · [Trial results](../round113/README.md) · [Hands](hands114.json) · [Playback](fresh.json) · [Audit](receipt.json)

## Listen

Each comparison uses the same seed, school, written bass and planned grips. R111 plays first and R114 second. Tempo feedback, releases and other attacks can change. The voice example isolates the new division attacks before replaying the whole texture. The full performance and the score link contain only the unedited R114 performance.

| Ground | Watch and play | Compare | Hear the part | Full |
|---|---|---|---|---|
| Chaconne in G | [742664](http://127.0.0.1:8831/listen/source-r114-moving) | [A/B](../../local/round114/continuonet-r114-moving.wav) | [Voice](../../local/round114/continuonet-r114-moving-voice.wav) | [18 s](../../local/round114/continuonet-r114-moving-full.wav) |
| Air in E minor | [744650](http://127.0.0.1:8831/listen/source-r114-cadence) | [A/B](../../local/round114/continuonet-r114-cadence.wav) | [Voice](../../local/round114/continuonet-r114-cadence-voice.wav) | [19 s](../../local/round114/continuonet-r114-cadence-full.wav) |
| Sicilienne in A | [742120](http://127.0.0.1:8831/listen/source-r114-compound) | [A/B](../../local/round114/continuonet-r114-compound.wav) | [Voice](../../local/round114/continuonet-r114-compound-voice.wav) | [15 s](../../local/round114/continuonet-r114-compound-full.wav) |
| Passacaille in E♭ | [744110](http://127.0.0.1:8831/listen/source-r114-answer) | [A/B](../../local/round114/continuonet-r114-answer.wav) | [Voice](../../local/round114/continuonet-r114-answer-voice.wav) | [16 s](../../local/round114/continuonet-r114-answer-full.wav) |

The Chaconne carries the line in the middle part, passes to the lower right-hand voice, and returns to the middle before the cadential trill. The E minor passage gives way around ten seconds. A fresh figure comes back near the end. In A, listen to the low part for two bass notes and the inner voice over the next four. The examples illustrate phrasing, without establishing that the player can identify these dances by ear.

## What changed

* The [approach](approach114.py) uses the existing grip graph and backward planner. When a passaggio has been played, a written 7–6–3 on the penultimate bass of a clause can require a different inversion one chord earlier. The reader checks the marked motion on the V–i continuation and reasserts the destination after updating the hand. An existing specific reservation takes priority. In four transpositions on the organ, every major arrival led up by semitone to the planned top voice, and all 12 minor arrivals retained their written third. Forty marked divisions played across the eight readings. A minor arrival does not acquire a leading tone just to meet the test.
* The [loop cut](exchange114.py) keeps the elapsed duration used to place the **original** exchange on an already depressed key. A shortened release can no longer move that exchange retroactively. The reader checks both contacts, minimum holds, the arrival of neighboring keys, overlap, reach and elapsed travel. The same held C now passes at a cut without a pause or edit. Two subsequent joins took 48 and 13 ms. Seven damaged exchanges failed even with recomputed history checksums.
* The [comparison](../round113/report.json) repeated exactly in 274 requests. The activity head adds 57 fitted coefficients to R110's 44,564 by the same storage convention. The total **44,621** includes alternate fits. The formal invitation and hand safeguards add no fitted values. The prior [16-chord memory check](history.json) and all 73 established full waves survived. All 364 sectional controls, 400 regressions, 185 native readings and 220 site-adapter requests passed.
* The [original site worker](fresh.json) reproduced all five freshly generated native readings, including a control, on 332 scheduled keys. The 147 designated attacks reached the keyboard. [Voice removal](sound.json) checked their contribution to the sampled audio. All 529 saved fragments resolved. These are local measurements. The checkpoint has no human preference score or deployment.

## Reproduce

Use the repository Python with `-IB` and a single compute thread. Run each build, first R113 then R114. Run R113's `capture113.py` with each of 111, 113, 114 for `selected`, `new`, `conditioned`, and `levels`. Repeat the first three with 113 and a third argument of `cold`. Run `report113.py`. Run `hands114.py` with 111 and 114. Keep these readers in separate processes.

For each new archive run the two R078 checks, R106 `sections106.py` on dev, fresh, draw and off, then R106 `history106.py`. R113's regression exits with the documented direction failure. The corrected reader must pass. Generate the takes in each folder using its respective script with 110 and 113 for the first experiment, then 111 and 114 for the second. Use R024's packer for each local takes directory, R093's link builder, [the whole-score server](../../dev/README.md), the respective audio check, R093's routes and fresh checks. Run `verify114.py` to rebuild both archives and verify the evidence. No production or practice files change.
