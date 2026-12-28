# Listen and mark a take

Start the private trainer from the ContinuoNet checkout with the sealed player and original site available. The first launch may need `--fetch-runtime` to cache the pinned Pyodide and NumPy files. The public site has no recording endpoint.

```sh
.venv/bin/python -IB dev/training/launch.py --port 8864 --data local/training/lasso173 \
  --player local/round173/player-b1873a67075b
```

Choose a bass and press **Play**. Draw a loop on the staff with a mouse, pen or finger. The player closes the loop when you lift. Blue rings show the noteheads whose centers are inside. A single head, several beats or notes on both sides of a barline can form one group. A key held across a barline counts once, even when its written bass has several tied heads. A rest or an ambiguous bass with no unique attack has no selectable key.

- **Y** or **Good** marks the group green. **N** or **Bad** marks it red. **Enter** opens the note field. Type a comment such as “Beat 4, no trill” and press **Enter** to leave the field. A comment alone carries no rating.
- **Undo lasso**, **⌘Z**, **Ctrl+Z** and **Esc** cancel a loop or deselect it. Saved ratings and comments stay in place. Undo in a comment edits text. Use **Edit bass** to return to score undo. Drawing a new loop leaves existing ratings in place. Choose a saved loop to change a rating. **Clear** removes the rating and keeps a written comment. Delete the comment as well to remove the entry.
- **Notes**, **Measure**, **Transition** and **Ending** describe the same circled keys. Crossing a barline suggests Transition. A loop spanning two successive rounds is always a transition. Use **Last round** during continuous playing to finish, then rate an ending.
- The visible notes at the start of your gesture decide the round. Audio continues while you draw. Faded notes belong to the prior round. After playback, select a round to review its written notes. For a loop across a repeat, switch between the two rounds to inspect both sides. On touch screens, use two fingers to scroll a long score.
- **Edit bass** restores the editor. **Saved takes** reopens a marked performance. An interrupted take reopens paused at the saved time. **Resume** keeps the prior ink, lassos and exact scheduled notes. Keys still down at that point start silently before the sound returns. **Replay** goes back to the beginning. **New take** starts a fresh reading. Resume plays only what the saved take contains. Share contains no marks or comments.

The first rating or comment saves the take in the private folder you chose. Wait for **Saved locally** before closing the page. Use **Retry save** if interrupted. Imported links have no verified generating input and stay separate. The browser collects feedback locally. It never trains or publishes a model.

## Prepare judgments

[Declare works and freeze a lasso plan](PREPARE.md) before collecting examples. Keep the plan, database, exports and free text on this computer.

```sh
.venv/bin/python -IB dev/training/store.py export --directory local/training/lasso173
```

A loop has one rating for exactly its selected note indices. The start and end times check that playback reached their releases. Uncircled notes have no rating, including simultaneous keys and notes between the selected attacks. Keep the full schedule for replay verification only. The evaluation files carry the selected notes and omit free text.

## Test in isolation

```sh
node --test dev/training/*.test.mjs
.venv/bin/python -IB dev/training/test_launch.py
.venv/bin/python -IB dev/training/test_store.py
.venv/bin/python -IB dev/training/test_prepare.py
node dev/training/test_browser.mjs --player local/round173/player-b1873a67075b
```

The browser test opens a separate loopback server and temporary database. It checks live drawing, repeated rounds, corrections, saved playback, touch input, export and replay verification.
