# Counted playback in one request

**All 17 complete scores passed the physical key and continuous finger checks.** The local production Python bridge sent each counted score to sealed R028 in one request, with the normal four-seed budget. Its returned schedule matched the MIDI pitches, attacks and releases of 2,302 contacts across 309 bass entries to within one microsecond. The written bass pitches, number of passes and final entries also matched.

The panel covers one, two, three, five and eight passes. It uses four ordinary presets, a tetrachord without its final note, two original exercises and the two thirds on the repeated-seventh pilot. All began at seed 71102. The three-pass harpsichord Descending tetrachord declined its first seed at MR09 committed motions. The one-pass organ Durezze e ligature declined at harmony, preparation and cadence. Both passed at 71103. No other retries or unexpected failures occurred.

| Score | Passes | Total bass entries | Bridge seconds |
|---|---:|---:|---:|
| Chromatic lament with final | 5 | 31 | 1.846 |
| Descending tetrachord without final | 8 | 32 | 2.175 |
| Original line of 31 with tonic | 1 | 32 | .834 |
| Descending tetrachord with final | 8 | 33 | .937 |

Median elapsed time was .579 s, range .061–2.175 s, including retries. Each value times a single native bridge invocation in a shared interpreter after imports. The sample cannot establish a duration limit or browser latency. No worker, browser, device, streaming splice or audio was exercised. A whole-score request gives the solver the complete future including the final bass. This test says nothing about joining separately generated rounds.

Run `.venv/bin/python -IB pretrain/round028/counts/check.py` from the checkout with the frozen archive and its extracted directory, the R023 validation request fixtures and the site specified in [check.py](check.py). The script verifies the player and bridge fingerprints. [Results](results.json) retain the exact bridge requests, failed stages, winner digests and elapsed times.
