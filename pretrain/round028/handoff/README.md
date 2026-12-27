# Two browser joins at the return to C minor

**Only the major reading has a verified pause-only repair under the sealed R028 verifier.** Both retained segments keep their original fingers, keys, relative timing and transfers in the primary comparison. No changes were made to the checkpoint, browser or player.

| Incoming from | Recorded seeds | Keys at zero | Earliest key-safe delay | Earliest with the original contacts and physical pair rules | Earliest accepted by the original verifier |
|---|---|---|---:|---:|---:|
| G major | 470812 → 972532 | pass | 0 ms | 94 ms | 94 ms |
| G minor | 500705 → 854555 | fail | 46.520425 ms | 46.520425 ms | None |

## Evidence

[Protocol](PLAN.md) · [Exact checks](results.json) · [Rival tests](controls.json) · [Captured requests](../live.json) · [Original playback analysis](../playback.json)

Replaying the four requests directly through the sealed reader reproduced the selected MIDI digests, 85 and 89 retained contacts, original no-gap failure witnesses, clipped releases and all six recorded arrival times to within 4 × 10⁻¹⁵ seconds. The bridge had no silence, thinning or manual hand requests on these scores. The retained first segment stops at tick 15360. The transport drops attacks in its last 10 ms and clips any later releases there. The intervention inserts one silent duration after that boundary and shifts every subsequent note and timing marker by the same amount. The test integrates both native tempo maps in integer clock units of 1/960000 ms. It compares every contact, finger and exchange before and after translation. The exact limiting inequality passes at the reported delay and fails one clock unit below. A separate sweep tests all whole milliseconds through 150.

* **Major.** The right fifth finger leaves G5 at the cut and has to strike G4 immediately. The unchanged solver requires 24 ms plus 70 ms for the octave. At 94 ms both the key audit and the archived assignment verifier pass. For these seeds a 60 or 80 ms cap is insufficient. There is zero extra reserve at 94 ms.
* **Minor.** The next D5 starts only 1.479575 ms after the old release. The 48 ms key-reset target needs another 46.520425 ms. Rounding up gives 47 ms. At that delay all recorded finger pairs and three dual-contact transfers meet the archived physical constraints, including original transfer duration, overlap, idle margins and quiet windows. **The archive still rejects the original witness.** The first clipped segment already fails when checked alone.

The browser shortens G4 from tick 16938 to 15360. Its original 1→2 exchange at ticks 14225–14277 lasts 40.0006 ms and leaves another 833.09 ms on the shortened key. The archive recomputes a preferred exchange at ticks 13313–13360 from the new duration. No silent delay after the cut can alter this midpoint. Later attacks are outside the shortened key and both quiet windows. Moving that exchange 713.26 ms earlier would occupy finger 2 while it is playing C5 and exceed the allowed 2–5 span to G5. The negative control also rejects a shortened overlap. A separate verifier for already committed transfers would need an explicit decision and coverage beyond these two examples.

## Controls and limits

Enumerating all 125 and 625 right-hand combinations in the first 120 ms of the incoming reading gave no improvement over the original assignment. The remaining hand was fixed. A complete solve at each whole millisecond first passed both checks at 80 and 47 ms respectively. Each of these fresh witnesses changed three earlier assignments. Neither is available once the first segment plays.

One unsplit three-pass solve per score used the original first seed and actual ending. Both passed the archive's key and hand checks. The major solve flagged a held-seventh fault at event 7. The minor solve reported no approach faults. These runs produce different performances. The study measures feasibility on two known failures. It establishes no listening preference or transport timing guarantee.

## Reproduction

Run from the project root with the packed reader unpacked at the indicated path.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round028/handoff
P=local/round028/player-63e9d31926b2
.venv/bin/python -IB "$D/study.py" "$P"
.venv/bin/python -IB "$D/controls.py" "$P"
```
