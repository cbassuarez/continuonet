# Meter twins at 80 quarter notes per minute

**All 24 R056 readings passed.** The meter changed the upper attack ticks in 11 of 12 pairs. Only the D-major organ pair (indices 1 and 3) kept the same notes. All pairs preserved the written bass attacks, registration and clock. In three harpsichord pairs the additional closing octave shifted by 3 ticks (0/2) or 5 ticks (12/14 and 20/22), under 4 ms at this tempo.

Eight C-minor approaches carried G5 across A♭2–G2 with B4 on the arrival. Eight D-minor approaches carried A4 across B♭2–A2 with C5 on the arrival. The sealed player verified the hands and obligations. The additional check looks for the actual crossing key and a sounding third of the right quality in the chosen grip. These counts cover the same designs twice on both instruments in both signatures.

The [plan](PLAN.md), [scores](panel.json) and [source digests](frozen.json) were locked before the first native reading. One draft had an earlier interval sequence and was replaced during the notation screen. The six final bodies are distinct, absent even as contiguous sequences in 268 prior bass shapes. The comparisons ignore octave, duration and starting pitch. The [baseline](baseline.json) keeps all 24 outcomes. It measures sensitivity to grouping and cannot show whether a reading sounds preferable.

Each record uses the R054 whole-job format with a separate tonic after two four-bar statements. Within each line the 3/4 harpsichord and organ requests precede their 6/8 twins. The style names are metadata only. Playback uses the R054 whole-reading harness and R033 clock control on R056 archive 67eddc763680. The caller imposes 750,000 microseconds per quarter, including the trajectory check. Symmetric differences compare unique upper onset ticks, keyed onsets, bass and other left-hand onsets. Pair totals count nonempty differences. The private decoded ledgers are in local/round057/transfer.

Run from the repository root. Both scripts verify existing output rather than replacing it.

```sh
.venv/bin/python -IB pretrain/round057/transfer/freeze57.py
.venv/bin/python -IB pretrain/round057/transfer/baseline57.py
```
