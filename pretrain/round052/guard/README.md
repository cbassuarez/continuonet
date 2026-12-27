# R052 handoffs and automatic timing

Tested installed reader `1b2a8b9c5ff3` against installed R051 `1a7ca55fea43`. These are selected, exposed native regressions. The checks cover emitted MIDI and hand state. They give no listening or held-panel evidence.

* All 33 earlier malformed width, cut and hand cases were rejected. The three local-index probes and 14 additional route checks all raised `Malformed written return` immediately. Replacing integer 1 by JSON true while preserving the other fields and recomputing the digest now fails even with a projection or `anticipate=False`. The matrix uses genuine hands with and without the optional width and includes tiny cuts, reference, opening and rise studies.
* Captured seven valid open tokens with the R051 reader in a separate process. They include an unmarked short hand, a rest, a split figure, an explicit held stroke and an organ. Replaying their sources plus 17 follow-ups with the original tokens produced 22 exact snapshot matches, including all explicit study cases. The two expected changes were the R030 case 0 cut after two events and the complete ordinary reply to that old hand. Both reproduced R051 with the stroke disabled. Snapshots cover MIDI, actions, finger assignments, trajectory, full join and outgoing token, plus memory and gesture statuses.
* R030 cases 0, 16 and 38 matched the explicit rise in MIDI, actions, fingering and full join. Standalone MIDI matched the closed continuation. Verified both delivered and retained grips, including releases, transfers, first attack, left hand and unrelated fingers. Recomputed history from actual retained contacts and tempo. Checked prior hand, pause, starts, obligations, clock and 120 ms posture. A preview, projected edit after the cut, projected rest on the target, zero floridity and organ each matched stroke off.
* In case 0, the gap pair moved from 11.396 and 37.694 ms to 71.882 and 39.448 ms. The third attack is now 120.096 ms after the bass. At a two-event cut this correctly changes the saved posture from three sounding pitches to two. The activity vector stayed identical. A one-event follow-up retained both stages, preserving previous contacts and tempo with zero pause. The full ordinary reply to either old or new hand produced the same outgoing token. The new hand worked with explicit rise and reference too.
* Case 32 declined near-identical timing. In case 78 the explicit rise was playable and shifted activity from +0.5 to −0.5. Automatic playback preserved the untreated MIDI and full handoff. The gap and activity comparisons for 78 describe the explicit counterfactual. Its token is separate from the ordinary result in the JSON.

Run both commands from the repository root. Raw handoffs stay in ignored local storage. The first script imports pinned verification code from R051 and R042. The second runs in a fresh interpreter, verifies the R052 archive and every installed manifest file and checks the native calls against the frozen comparison.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -IB pretrain/round052/guard/archive51.py
.venv/bin/python -IB pretrain/round052/guard/check.py local/round052/player-1b2a8b9c5ff3
```
