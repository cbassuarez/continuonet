# Continuation records and short jobs

**Final seal [1d47a3183c3d](1d47a3183c3d-history.json) passed all 25 legitimate jobs and cleanly refused all 30 malformed histories.** The [split-reading audit](README.md) separately reports musical and physical changes across the original 38 pairs.

| Seal | Legitimate jobs | Clean malformed-record refusals | Invalid acceptances | Uncaught exceptions |
|---|---:|---:|---:|---:|
| [Initial fab4aff88a7e](fab4aff88a7e-history.json) | 25 / 25 | 12 / 30 | 11 | 7 |
| [Revised 2f723e5bee43](2f723e5bee43-history.json) | 25 / 25 | 27 / 30 | 3 | 0 |
| [Final 1d47a3183c3d](1d47a3183c3d-history.json) | 25 / 25 | 30 / 30 | 0 | 0 |

The initial seal admitted malformed starts, stage counts and rank information. Some invalid record shapes raised unexpected exceptions. The revised seal handled those cases but still accepted three inconsistent records. The final seal refused all three.

* The same promised destination occurred twice.
* A redundant tempo point inside a held key was presented as a segment start. Pruning there would split a sounding key.
* A second start was retained even though its suffix already spanned at least 1,100 ms. That suffix would already have displaced the older block.

The three fixtures have fresh payload digests to test consistency of the record itself. A separate stale-digest case checks detection of accidental corruption. The test also changes a returned trace and requires the reader to reject stale evidence.

## What was actually retained

[history.py](history.py) uses four original chains selected in development on fab4aff88a7e. Three start with five individually generated half-beat segments, followed by a complete ending. The fourth starts at seed 284715 with 72 contacts, a finger exchange and two promised destinations. Five single-beat jobs and a final uncut reading follow.

| Final-seal chain | Jobs | Most jobs stored together | Contacts in full timeline | Contacts retained after close |
|---|---:|---:|---:|---:|
| Steps | 6 | 4 | 38 | 18 |
| Fifth | 6 | 3 | 38 | 18 |
| Sixth | 6 | 4 | 36 | 17 |
| Exchange | 7 | 2 | 107 | 15 |

All three seals preserved the first finger exchange through the second job. The third job dropped the original 72 contacts from storage once enough time had elapsed. The complete timeline remained playable through the final 107th contact, including that earlier transfer. A separate two-key clock test retained both contacts at 1,099 ms and one at 1,100 and 1,101 ms on every seal.

At each acceptance the test compares every emitted key and finger, both sides of each exchange and the absolute clock with a complete unpruned history. It uses two ticks per millisecond of added delay. It derives the expected suffix independently from elapsed time and the 1,100 ms horizon. The stock key audit and assignment verifier check each retained state and the complete timeline.

## Reproduction

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -IB pretrain/round029/audit/history.py local/round029/player-1d47a3183c3d
```

A clean rejection must be a ValueError or the reader's NoReading subtype. The script writes a summary beside itself and exits nonzero for an accepted malformed fixture, unexpected exception or failed legitimate chain.
