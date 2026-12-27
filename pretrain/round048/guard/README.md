# R048 ordinary upper strokes through a handoff

Run from the checkout in a fresh interpreter.

```sh
.venv/bin/python -IB pretrain/round048/guard/check.py local/round048/player-0a2d2d20a6ae
```

The script checks the archive digest and extracted manifest, then uses one native reader process. The five exercises were selected from the exposed contact panel for timing and edit sensitivity. These are regression tests. They do not estimate the frequency of playable gestures in new music or listener preferences.

| Request | Whole and empty handoff | Cut at event | Cut after event | Restart same cue with that token |
|---|---|---|---|---|
| R030 arc 1, crush | Both played | Preview blocked | Played | Played |
| R030 rise 1, held up | Both played | Preview blocked | Incomplete hand blocked | Played |
| R024 quick organ 3, held up | Both played | Preview blocked | Played | Grip or carry count blocked |
| R046 44 at 18, held up | Both played | — | — | — |
| R046 47 at 17, crush | Both played | — | — | — |

The three short exercises also test the same projected schedule, silence on the target, and deletion of later upper attacks only in the proposed gesture. Only the intact schedule allows all three gestures. Earlier silence preserves the arc gesture and removes required holds for the other two. Removing only the carried upper keys also blocks both held gestures. Every refusal must match the ordinary call with the same cut and edit, including its token.

For each reading the audit checks actions against decoded MIDI, both hands and retained seventh obligations. For each token it separately reconstructs clipped key times, the current upper pitches after 120 ms and the last 16 measured entries from the committed keys and tempo. At a continuation it also verifies the old and new physical hands together, adding any stated pause to the timeline. These fixtures use two stages at most, with the previous stage pruned from physical storage. A fresh request at event 3 nested while another call has a cut at event 2 still matches its independent reading. Cancellation during the candidate projection restores the surrounding context. A stale measured token, changed stroke trace, detached stroke alias and Boolean event all fail their checks. Replaying afterward gives the same evidence and key contacts.

The results are in [0a2d2d20a6ae.json](0a2d2d20a6ae.json). Positions in `history_delta` count from the beginning of the stored history, so 18 and 17 on the longer exercises land at 12 and 11. All positions are zero-based.

Of 33 paired requests, 18 played the gesture and 15 declined. All 13 accepted token-bearing requests changed just one measured observation. Two also changed the 120 ms posture. The accepted and declined continuation checks include nonzero pauses of 35 and 32 ms respectively. Each preserved the corresponding ordinary pause.
