# R023 figure and hand instructions

The final archive `50e43788b5e3` and its predecessor `ff3841f93e60` each
verified all 45 requests on their first seed. The MIDI digests and final
note schedules matched between archives for every request.

| Saved material | Requests | Check |
| --- | ---: | --- |
| Held figures | 12 | A single figure position over the middle bass, including solo and octave |
| Signed figures | 12 | Written alterations and required sounding pitch classes |
| Moving figures | 12 | Each of the two subdivisions checked separately |
| Additional hand and rest cases | 9 | Both instruments, including repeated silence |

The 36 figure exercises used their captured harpsichord settings. The nine
additional requests came from the 92 default and 40 mixed examples in the
[model audit](RESULTS.md). They repeat the underlying model calls and also
check the frozen Python adapter's output after the instructions take effect.
All 14 edited occurrences had the requested keys during the marked window,
allowing 10 ms at the edges. Three had just the bass, three the bass and its
octave, and eight had no active keys. No browser or audio renderer ran.

The underlying scores had 191 explicit interval matches. A negative control
with the duplicate interval `22` marked the second bass unreadable. The 45
requests represent 41 distinct model inputs, 40 distinct MIDI outputs and 44
distinct final schedules. A plain chord, solo and octave can share one model
input and then sound different after the adapter applies the instruction.
The two moving figures `4-#` and `54-#` gave identical schedules on this bass.

## Reproduce offline

Run from the repository root with the saved local R022 figure and coverage
reports and `local/checkpoint/live/bridge.py`. The script checks the adapter
against the digest in the original capture before loading it. The saved reports
are inputs only. No previous performance is fed back into the player.

```sh
.venv/bin/python -IB pretrain/round023/validation/palette.py local/round023/player-50e43788b5e3.zip
.venv/bin/python -IB pretrain/round023/validation/palette.py local/round023/player-ff3841f93e60
```

The two ledgers in `local/round023/validation/*-palette.json` contain source
hashes, inputs, reader flags, realized pitch requirements, edited windows,
individual MIDI digests and final schedule digests.
