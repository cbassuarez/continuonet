# Does the first pulse still match after holding the played history fixed?

**On fresh lines all four arms match the same six of 20 retained forecasts.** The combined treatment changes the rhythm class of three of those 20 slots. All three still miss their forecast. On the known panel it gains six matches, including four opening triples from two paired keyboard designs.

[Reproduction script](check.py) · [Per-line results and retained slots](results.json) · [Original comparison](../results.json)

| Panel and selection | R056 | Extra windows | Balance | Both |
|---|---:|---:|---:|---:|
| Known, own logged divisions | 10/51 | 8/50 | 14/47 | 13/49 |
| Common slots | 10/45 | 6/45 | 12/45 | 12/45 |
| Also beginning on the pulse | 8/34 | 4/34 | 10/34 | 10/34 |
| Also identical prior contacts | 1/15 | 1/15 | 2/15 | 7/15 |
| Fresh, own logged divisions | 16/60 | 18/58 | 24/61 | 21/60 |
| Common slots | 16/55 | 17/55 | 19/55 | 17/55 |
| Also beginning on the pulse | 9/35 | 10/35 | 12/35 | 12/35 |
| Also identical prior contacts | 6/20 | 6/20 | 6/20 | 6/20 |

A hit means the highest forecast class equals the final MIDI rhythm in the containing dotted quarter. The [original counter](../run.py#L56) includes slots starting partway through that pulse, including 22/60 fresh R056 and 21/60 fresh combined decisions. Match case and slot across all four 6/8 outputs. Then require the slot to start exactly at a multiple of 1,440 ticks. Finally compare every preceding note on all three tracks, clipping each release at the slot boundary. The top forecasts then agree across arms. The saved data cannot verify equality of full forecast vectors or earlier finger assignments.

This post-hoc subset conditions on successful divisions and shared earlier outcomes. It favors early slots. Five fresh lines remain, one supplying ten observations. The result describes those decisions only. Fixed seeds also leave candidate order relevant because [new windows](../build.py#L31) can reassign existing options to different [draw indices](../../../local/round056/player-67eddc763680/voice13.py#L96). The primary whole-reading comparison and its acceptance criteria remain unchanged.

Run `.venv/bin/python -IB pretrain/round057/history/check.py` at the repository root. It checks all eight saved capture hashes together, reconstructs slot starts from the two written panels, verifies clocks and bass attacks, recomputes pulse classes from final contacts and checks the saved report byte for byte. No new performance is generated.
