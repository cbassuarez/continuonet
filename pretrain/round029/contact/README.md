# Preparing a clipped hand before commitment

**29 of 36 known R028 pairs now join within 80 ms, up from 24.** All 24 prior successes kept the same minimum pause. Every accepted join passed the stock key and substitution checks, preserving the entire prepared prefix. This is development evidence from the original 36 pairs. The two earlier page failures are separate controls.

[Plan](PLAN.md) · [Runtime](contact29.py) · [All requests and outcomes](results.json) · [Independent controls](checks.json)

## Caller contract

Only [contact29.py](contact29.py) ships. It imports the sealed player's fingers15, keyaudit and substitution15 modules plus the standard library.

```python
first = contact29.solve(None, clipped_first)
if first is not None:
    merged = contact29.solve(first, clipped_next, max_ms=80)
```

Each segment supplies the actual retained assignment rows, a tempo map beginning at tick zero and a positive cut tick at 960 PPQ. Remove discarded lookahead notes and clip retained releases to the actual transport boundary before calling. Include both sides of any originally scheduled exchange in the assignment's transfer field. A first call with previous=None is essential before committing the cut. Always feed the returned witness forward. A previously committed invalid segment is refused.

A successful result includes the cumulative rows, tempo and cut and these last-step fields.

| Field | Meaning |
|---|---|
| start | Absolute tick of the incoming origin in the merged conductor |
| pause_ms | Added whole milliseconds after the previous cut |
| edits | Number of incoming assignments changed, counting a new, removed or altered exchange once per affected key |

One 960000-microsecond quarter tempo event during a pause gives exactly one tick per millisecond. The incoming tempo starts again at start. Its attacks, releases and tempo events all translate by that one tick offset. If scheduling directly in seconds, add pause_ms divided by 1000 to the prior scheduled end before placing the incoming clock. A refusal returns None. Neither input is mutated. Results may be passed through JSON before reuse.

## Decision

Verify the committed prefix as received. Preserve the original incoming assignments whenever they work at zero delay. Otherwise expand eligible incoming right-hand contacts at the stock exchange windows, letting two identical fingers collapse into an uninterrupted hold. Each release of the committed hand supplies an exact lower bound on when each future finger is available, including both sides of an earlier exchange. The first dynamic-programming pass minimizes the worst required delay over active contact pairs. The second minimizes edited assignments at the first key-safe delay, then exchanges and pair cost. Verify the entire merged hand again. No pitch, hand, onset pattern, release pattern or key order is searched.

The search admits at most 4,096 states and 240,000 finger attempts per hand per pass. Exceeding a limit fails closed. A nonnegative integer budget controls silence. No search beyond 1,100 ms is necessary for the archived pair and key limits. Newly prepared exchanges are decisions about unplayed material only. The solver has no authority over harmonic accuracy, style or whether a pause sounds appropriate.

## Results

| Allowed silence | R028 incoming fingering | R029 preparation and incoming fingering |
|---|---:|---:|
| None | 8 | 10 |
| Through 20 ms | 11 | 13 |
| Through 40 ms | 16 | 19 |
| Through 60 ms | 20 | 24 |
| Through 80 ms | 24 | 29 |

All five previously clipped transfer failures were prepared by holding the original attack finger through the shortened key. Each retained its previous pitch, onset, finger and clipped release. Four then joined. A fifth new join, seed 284731, needed 80 ms and four incoming assignments, including two new exchanges. A third call preserved all 104 earlier contacts and both exchanges. A corrupted earlier exchange was refused.

Seven joins needed neither silence nor changes to incoming fingers after initial preparation. Three needed incoming fingers alone, twelve needed only silence and seven needed both. The remaining seven were refused. Fourteen of eighteen harpsichord pairs and fifteen of eighteen organ pairs joined. Both 763 lines joined in all six cases each. Two of these physically successful readings still carry earlier source cadence faults. Results on the other grounds were four of six each on descent, compound and low, and five of six on triple.

The 29 joined witnesses contained 2,913 contacts, including 1,998 committed contacts and 20 exchanges across both segments. Replaying every offered minimum with a 1 ms smaller budget failed whenever the pause was positive. All committed keys and exchanges kept their absolute times. Every incoming key retained its timing relative to the new origin. The repeated call also reproduced the witness exactly.

## Earlier browser controls

The minor case at seeds 500705 and 854555 now omits the exchange on the shortened G before committing the first segment. It joins at 47 ms with 89 contacts. Handing the stale clipped transfer in as a committed witness is still refused. The major case at seeds 470812 and 972532 remains outside the default budget. An explicit 94 ms budget passed without any finger changes. Neither result is a browser playback claim.

## Checks and timing

[check.py](check.py) compares 32 short contact pairs against exhaustive enumeration of both incoming finger choices and whole-millisecond timing. All agree, including 18 refusals. Additional checks cover duplicate pitches, crossing, a malformed tempo map, immutable history, repeated merged clocks, a changed past exchange and an invalid previous grip.

The first measured calls on this host had median preparation and joining times of about 2.2 and 9.5 ms respectively. The largest measured join was 33.7 ms. These native Python numbers exclude music generation, independent checks and repeat trials. They give no browser or audio scheduling guarantee. The measured fields vary on replay.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round029/contact
P=local/round028/player-63e9d31926b2
.venv/bin/python -IB "$D/evidence.py" "$P"
.venv/bin/python -IB "$D/check.py" "$P"
```
