# Giving a moving finger time to leave

**Seven known terminal holds repaired, no changed successes.** The issue was a moving support held to the next attack, or an earlier silent transfer whose timing depended on an exact release. All seven cases share seed 25636 and two related 2/4 bass lines. R024 already played all 168 further terminal cases successfully. The new rule has passed a mechanical boundary test, but its ability to rescue an independent score remains open. Keep it diagnostic under the [original decision rule](PLAN.md). No change to the shared reader or existing archive.

## What the player does

[anticipate25.py](anticipate25.py) gives the inherited solver **one** more proposal when a final 763 still lacks its held seventh after all existing attempts end in “Earlier fingers required.” The score supplies the next grip. The module reads a committed transfer only when both fingers have already completed the exchange. The change is made through order15 in the approach, before the player evaluates finger travel and remembers the contact.

1. A newly struck, free right-hand support may need its finger on another key. Allow the native minimum flight time of 24 ms plus the distance in tenths of a white key, in milliseconds. Round up by one tick. Keep at least 120 ms of contact and 21% of the slot. The order can only shorten a structural placement or spread originally reaching the join.
2. An earlier silent transfer is tied to the full planned length of its note. If the fresh proposal would lengthen that note to the join, restore the exact pre-existing release schedule inside the approach. A new exchange, an altered old exchange or a different prior release fails the comparison.
3. Leave incoming resolutions, ties, preparations, the retained seventh, handoffs, bound figures, ornament attacks and existing release orders alone. No earlier decision or seed is redrawn by this rule. The solver can choose a different gesture inside the approach and arrival. The surrounding movement can therefore differ beyond the single release.

The proposal passes R024's complete guarded solver and fixed-prefix fingering proof. The layer also compares every earlier assignment **including its full release**, every left-hand assignment anywhere in the score, the decoded MIDI and explicit transfer records. The native checks keep the clock, registration, literal figures, obligations, prior grips and measured closure. An acceptance must contain a proposed release in the selected voice log and actual decoded contacts. A refusal returns the original object unchanged. In the cancellation test the native hooks were restored. Disabling the release channel on the first example restored the refusal.

## Evidence

[Development freeze](frozen.json) · [main evaluation](checks.json) · [extra pressure protocol](PRESSURE.md) and [results](pressure.json) · [contact protocol](GEOMETRY.md) and [results](geometry.json)

| Original exercises | Requests | Already correct for target | Offered | Repaired | New declines |
|---|---:|---:|---:|---:|---:|
| R024 short 2/4 | 96 | 89 | 7 | 7 | 0 |
| Former 6/8 failures already repaired by R024 | 9 | 9 | 0 | 0 | 0 |
| Six new layouts | 72 | 72 | 0 | 0 | 0 |
| Eight further preparation and register probes | 96 | 96 | 0 | 0 | 0 |

The five extra controls were unchanged, including short 3.12, an interior approach, a non-cadence mode and an ordinary close. The plain sixth control retains R024's diagnostic for doubling the departing bass. That case does not involve a retained seventh. The control summary counts repairs only where a target quality was assigned.

The seven repairs preserved 178 complete earlier or left-hand contacts in total, including three silent transfers. Removing the transfer rule still repaired six readings. Keeping only that rule repaired the seventh, the F-sharp minor arrival in the B minor harpsichord exercise. In that reading the original release was six ticks before the join. Lengthening the contact by six ticks would have displaced both ends of an earlier finger exchange. The only valid offer preserved its exact release.

On the C minor harpsichord example with major G arrival, the seventh sounds once from tick 7,680 through 11,491 across the arrival at 9,600, about 6.155 s from the start. Its earlier realization released at 8,630 and attacked again at 9,630. A newly struck moving support releases 47 ticks before the join in the accepted proposal. The actual output changes six former and four new right-hand contact tuples. It includes a different approach gesture. This is a matched performance with a verified held pitch, unsuitable for attributing a listening preference to one lift alone.

All seven original MIDI pairs are in the ignored local directory under their SHA-256 names. For the example above, compare [source](../../../local/round025/anticipate/f18591133019cb8345c5777381ba7cf6af93848f8f726a215ef3791ed57d369e.mid) and [proposal](../../../local/round025/anticipate/78fb8772a6020b129522f82a4c11b2d773da914abbc962b997374f4adea49fdd.mid). The development file lists all hashes. These are new realizations of original exercises. No listening judgment is recorded.

The synthetic check uses a single abstract contact geometry at twelve chromatic locations, two destination distances, four durations and three tempi. With earlier fingers pinned, the unmodified closing contacts had no witness. The scheduled release admitted 240 legal outcomes and abstained in 48 short contexts without room. At a sixteenth note the shortest settings at 106 and 140 BPM abstained throughout. These are variations of one constraint problem. They add no independent musical examples.

## Integration boundary

Copy only [anticipate25.py](anticipate25.py) to r025/anticipate/ in an experimental player. Within the existing single-request reader lock, import the drop-in callback.

```python
from r025.anticipate.anticipate25 import initial

p, packet = initial(packet, respond)
```

If the caller already owns the inherited initial step, use `plan(base, packet, respond, report=log)` once immediately after that step and before the trace is promoted to round024. The base must still have round022. The optional list receives a refusal reason or accepted decision for an eligible case. A successful offer puts `anticipate25` in the trace with the original digest, cutoff, number pinned and release orders. Calls operate by temporary hooks inside R024's job lock. Do not stack them, replace the imported R024 initial function itself, or use them concurrently outside that lock. Only native Python was tested. The reader's later optional interventions require their own end-to-end checks.

## Local reproduction

Use local/round024/player-5ac06f1b0ab5. The runner checks every file listed in its manifest and binds the study to the earlier panel hashes. The module, panel and main evaluation were frozen before the first new reading. The second panel was specified after the first had no opportunities. The contact boundary test followed the second ceiling. No model coefficients, search limits or score inputs changed in response.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round025/anticipate
.venv/bin/python -IB "$D/verify.py" dev
.venv/bin/python -IB "$D/verify.py" evaluate
.venv/bin/python -IB "$D/pressure.py"
.venv/bin/python -IB "$D/geometry.py"
.venv/bin/python -IB "$D/test_anticipate.py"
```

All seven unit and entry-point tests passed. The inherited reader emits resource warnings from opening model JSON during the unittest run. Those files remain unchanged. The same [source credits](../../../player/SOURCES.md) and [noncommercial share-alike license](../../../player/ACoRD-LICENSE.txt) apply to the player's generated material.
