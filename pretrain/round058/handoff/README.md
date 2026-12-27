# R058 native handoff checks

Run from the repository root with the sealed R056 and R058 directories and zip files present.

```sh
.venv/bin/python -IB pretrain/round058/handoff/subjects.py
.venv/bin/python -IB pretrain/round058/handoff/verify58.py
```

The first process captures ordinary R056 controls. The second uses R058 for both ordinary and explicit requests. Both verify archive hashes, manifest contents, extracted source and input panels. Full numeric traces and refusal reasons stay under `local/round058/handoff`. [results.json](results.json) gives the summary. The 32 exposed scores use their original seeds. Counts across cuts and offers reuse the same scores.

## Design

* All 24 R057 jobs use their supplied two passes and finish with the R057 clock of 750,000 microseconds per quarter. Only this panel fixes the clock. The 24 empty-continuation ordinary MIDI hashes match the saved R057 baseline. Six of these jobs also stop before the second statement and submit the retained hand to a single statement with finish.
* Four short R048 and R047 examples exercise the uncut reading, a cut just before the target, a cut just after it, and a replay using the first cut's hand. R054 jobs 8 and 22 contain automatic rolls and endings. R052 jobs 46 and 66 contain automatic rises. Each uses the native clock.
* Offer off, alternate and lower turn separately. An alternate or lower turn at a cut targets the discarded preview. On automatic rises the alternate targets the occupied event. The remaining alternates search normally. The short controls also address their original crush, held-up stroke or lower turn directly.
* Check decoded MIDI against assigned keys and rendered actions, full and emitted hand feasibility, transferred fingers, native joins, retained seventh duties, directed cadential motion, and the join to prior physical contacts. Rebuild the clipped token, last posture and 16-place observation history from actual keys and ticks with the pinned R048 reference. Use independently rounded 36-bit log times for R053. On job 18 the discarded second statement at the cut fails a full-score seventh test even in R056. All seventh duties of the retained statement pass.
* A decline or off must preserve the complete ordinary handoff, fingers, actions and MIDI. A played upper stroke may replace fresh notes in one slot and recompute its heard voices. Incoming held keys, bass, other slots, their hearing and exact finger assignments remain locked. A lower turn may shorten one principal and add its two left contacts. Verify both the full assignment and the emitted token, plus clock, guide, earlier observations, automatic plans and source reference. Only the touched upper slot may change observed activity. Automatic R052 timing is retained in the separate prior witness.

## Results

Across 56 settings, 54 ordinary readings match R056 and two refusals match the existing continued-hand errors. The quick organ replay exceeded 80 ms and bass813 could not reopen the entrance grip. Their seven explicit variants remain unavailable.

| Request | Played | Declined | Off | Unavailable |
|---|---:|---:|---:|---:|
| Off | 0 | 0 | 54 | 2 |
| Alternate | 2 | 52 | 0 | 2 |
| Crush | 3 | 1 | 0 | 0 |
| Held up | 4 | 3 | 0 | 1 |
| Lower turn | 6 | 48 | 0 | 2 |

The R057 jobs preserve all six automatic spreads. All 24 alternate requests decline. Lower turns play on jobs 0, 20 and 22 at zero-based events 11, 4 and 4. Job 0 also accepts one on the continued return at event 5. Both positive alternates are on the separate R054 roll examples, with the automatic roll and ending intact.

All nine upper changes updated the observed activity at the host alone. Two cuts also changed the measured final posture. No lower turn changed the upper history. Three accepted prefixes (crush, held up, lower turn) and their ordinary counterparts fed six further readings. Each pair played the same next MIDI, with matching pauses of 0, 32 and 34 ms respectively. All six damaged-token controls refused a one-tick change to a retained key release.

These are offline native checks of previously exposed exercises. They do not estimate preference, generalization, historical prevalence, actual acoustic masking or browser behavior.
