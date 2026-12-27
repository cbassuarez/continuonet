# Can a separately solved next statement follow the one already played?

**24 of 36 joins passed the physical checks with a pause of at most 80 ms, preserving all earlier contacts.** Five joined unchanged. Reassigning incoming fingers let three more join without a pause and shortened five other waits. All 24 could be played with the original fingers if given enough time within the cap. None of the remaining twelve could be recovered by combining these choices.

[Protocol](PLAN.md) · [Frozen requests](frozen.json) · [All results](results.json) · [Independent replay](checks.json)

## How many pass within each limit

Every count uses all 36 requested pairs. Each column includes its less invasive alternatives. These are cumulative counts by allowed delay, in whole milliseconds.

| Maximum pause | Original fingers | Incoming right hand available | Both incoming hands available |
|---:|---:|---:|---:|
| 0 ms | 5 | 6 | 8 |
| 20 ms | 7 | 8 | 11 |
| 40 ms | 14 | 16 | 16 |
| 60 ms | 19 | 20 | 20 |
| 80 ms | 24 | 24 | 24 |

The 19 nonzero pauses with fixed fingers ran from 3 to 68 ms, median 44 ms. Across the same 24 passing pairs the sum of minimum pauses went from 823 to 667 ms when both incoming hands were available. These values sit at solver limits. They carry no engineering reserve and supply no evidence of a musically preferred delay.

| Ground | Unchanged | No pause with incoming choice | Pass within 80 ms | Clipped transfer rejection | Right hand blocked |
|---|---:|---:|---:|---:|---:|
| C minor, 763 to V | 1 | 1 | 3 | 3 | 0 |
| C minor, 763 to v | 3 | 3 | 6 | 0 | 0 |
| C descent in 2/4 | 0 | 1 | 3 | 1 | 2 |
| D in 3/4 | 1 | 1 | 5 | 0 | 1 |
| E minor in 6/8 | 0 | 1 | 4 | 0 | 2 |
| Low B minor in 4/4 | 0 | 1 | 3 | 1 | 2 |
| Harpsichord across lines | 2 | 3 | 12 | 1 | 5 |
| Organ across lines | 3 | 5 | 12 | 4 | 2 |

There were six pairs per line, eighteen per instrument. All 72 individual reader requests played on the specified seed. The 36 joins contained 3,714 retained contacts and 22 transfers. The school, keyboard and seed choices are repeated probes on six short lines. They do not estimate a style effect. Two pairs carried a source cadence diagnostic about the retained seventh and the third and sixth lines. One pair failed the cut check. The other, seed 284708, joined unchanged. Excluding both leaves 23 physically passing pairs without those diagnostics.

## What mattered

* The transport clipped one release in 26 pairs. It dropped no attack inside the last 10 ms of those segments. Five clipped keys contained a recorded exchange whose preferred window changed after trimming. Four were G4 and one F♯5. Four new windows moved earlier and one vanished. The recorded exchanges still passed interval checks in isolation. The sealed verifier rejected them. All five were excluded before the join search.
* At zero delay, nine pairs violated key reset, 24 had insufficient same-finger travel time and 19 had a crossing or extension shortfall. Categories overlap. The separate finger verifier alone passed seven, while requiring a safe keyboard as well left five.
* Of the remaining seven failures at 80 ms, five blocked the first incoming right attack, one blocked the second, and one only failed at attack six, 1.248 seconds into the new passage. The independent check exhausted possible incoming fingers through those points using only the direct pair verifier. A grip that works at the entry can still leave no way to continue it.
* Three no-pause rescues used a single different finger at the first attack. Seed 284716 changed right finger 4 to 5 on E5. Seeds 284726 and 284736 changed the left thumb to finger 2 on the written bass. Every pitch and onset stayed fixed. Of the five shorter pauses, seed 284705 needed two right-hand changes, the second 1.269 seconds in. The major and minor C examples gained 16 and 10 ms respectively.

## Verification and limits

Each first request played two statements with the next opening bar as lookahead. The incoming request played one statement with a final home bar. We used the observed transport clipping rule from the [prior two joins](../handoff/README.md). A pause translates the entire incoming clock. Every candidate holds the clipped prefix, all key and transfer timing and both overlapping fingers in each exchange. The dynamic program uses the sealed reader's hand constraints, minimizing the number of incoming changes before pair cost. An already playable hand remains unchanged. Every accepted candidate passed the archived key audit and substitution verifier plus a separate contact-interval check. No search cap was reached.

The replay regenerated all sources, reconstructed 32 distinct passing assignments from the recorded edits, and verified the fingerprints. One-tick disturbances of a recorded exchange failed verification in all 13 witnesses containing transfers. Both prior browser joins remained separate controls. The major needed more than the cap, and the minor failed the clipped-transfer gate. No browser, audio playback or deployment test was performed here.

A future transport should verify the clipped prefix before attempting to repair the incoming grip. Preserve the original exchange provenance when investigating clipped holds. This experiment gives no permission to override the stock verifier. Where the prefix passes, giving the hand solver the actual previous fingers and at least the first several upcoming attacks merits a separate prospective test.

## Reproduction

Run in the project root. The saved requests and the helper from the earlier study are hash checked.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round028/stream
P=local/round028/player-63e9d31926b2
.venv/bin/python -IB "$D/run.py" "$P"
.venv/bin/python -IB "$D/check.py" "$P"
```
