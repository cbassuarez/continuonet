# Listen and mark a take

Run from the ContinuoNet checkout with a sealed player and the original site available. The first launch may need `--fetch-runtime` to cache the pinned Pyodide and NumPy files. The ordinary local lab on this port is the training view. The public site has no recording endpoint.

```sh
.venv/bin/python -IB dev/training/launch.py --port 8860 --player local/round165/player-87834deebbb4
```

Choose a bass and press Play. Click inside a measure, on a barline, or on End. Each click advances through good, bad and unmarked. The select menu and buttons do the same thing without needing to hit a narrow barline. An ending is a separate judgment from the final measure. For continuous playback press Last round to ask the reader to finish.

- The notes on the staff decide which round a click rates. Faded notes still belong to the previous round. As the player writes new notes, each column switches separately. A barline follows the column immediately before it. The round selector shows which take a click marked.
- **Y** and **N** mark the sounding measure. Shift-click a target to add a note such as “Beat 4, no trill”. Focus in the note field holds that selection as the next measure begins.
- Choose a round to correct an earlier decision. Follow returns to the live position. Edit bass restores the usual editor.
- Replay uses the exact scheduled notes. Saved takes reopens a marked performance on this checkpoint. Normal Play starts a fresh take. Share contains no marks or comments.

A first mark or note saves the take on this machine. The database stays under ignored `local/training/`. Wait for “Saved locally” before closing the page. Retry save if the server was interrupted. A browser replay of an imported link has no verified generating input and is kept apart from new training examples.

## Prepare training examples

[Declare whole works and a session](PREPARE.md) before collecting training examples. A UI trial belongs outside the fitting window.

```sh
.venv/bin/python -IB dev/training/store.py export
```

The private export contains the current runs, labels, eligible votes and a separate retraction history. A label is eligible only when it has an explicit good or bad rating on a generated performance and playback reached its end. Join by run ID and revision. Preserve the scope of each judgment. A comment alone supplies no polarity. Avoid counting overlapping windows as independent examples.

Reproduce the issued keys and timings with `verify.py --player PATH --adapter PATH` in a fresh interpreter. The adapter directory contains the original local bridge, organ registration, scheduling module and target map from this session. No fitting or public upload runs in the browser. Keep the database, exported records and notes local.

## Verify without adding examples

```sh
node --test dev/training/map.test.mjs
.venv/bin/python -IB dev/training/test_store.py -v
node dev/training/test_browser.mjs --player local/round165/player-87834deebbb4
```

The browser test opens a separate loopback server and temporary database. It checks clicks, corrections, notes, saved replay, stop, continuous playback and the last round.
