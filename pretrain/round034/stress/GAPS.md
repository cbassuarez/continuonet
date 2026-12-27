# What happened to the ten interrupted sevenths?

Every exception contains G♯4 on the approach **and** on the arrival. The upper hand releases it and strikes it again. None of the ten holds a G♯ in any octave across the bass change. The written G♯2 is always present at the arrival. The original 86/96 verdict stands.

The ten joins occur in six requests and four distinct MIDI files. All are in C-sharp minor at quarter 98. The approach is A2 with figures 7, 6 and 3. Its seventh becomes the upper G♯ of the dominant. The time gaps below measure releases and attacks in the actual tempo map. An instrument may keep ringing during a key gap.

| Instrument and arrival | Joins | Planned G♯ | G♯4 gap | What the keys did |
|---|---:|---|---:|---|
| Organ, major | 8 | Lowest G♯3 to highest G♯4 | 64.16 ms first, 49.59 ms second | G♯4 was already moving above G♯3. It released just before the bass and returned 53.15 or 36.53 ms after it. |
| Harpsichord, major | 1 | Lowest G♯4 throughout | 520.89 ms | A G♯5 also sounded until 26.27 ms before the change. G♯4 reentered with the bass. |
| Harpsichord, minor | 1 | Highest G♯4 to middle G♯4 | 660.74 ms | A moving upper part released G♯4 early. It returned 22.88 ms after the bass. |

On organ, the same seed 34189 appears in all four schools and both statements. The player's reserved voicing would change an earlier action or the left hand. Its attempts to withdraw optional activity failed the earlier-finger check. The harpsichord major case at seed 34201 failed the complete-arrival check on all three attempts. The minor case at seed 34189 first missed the explicit figure coverage threshold. Two further attempts failed the complete-arrival check. Every case kept the original reading.

## Was the break necessary?

In a separate mechanical test, merge the two G♯4 contacts, keep the first attack and final release, and leave every other contact and tempo event unchanged. Check both the original fingers and a fresh physical solve. **All eight organ joins pass even with the existing fingers**, including both joins together in each reading. The held key would still be a separate upper part on the approach. The planned lowest note is G♯3 and the original third and sixth paths also miss the reserved motion. The merged notes therefore do not establish a correct ranked cadence.

The same merge fails both harpsichord cases. In the major case the cumulative right-hand grip fails at tick 5040, before the arrival, when A4 joins G♯4, C♯5 and G♯5. In the minor case the solver cannot carry a continuous fingering into the returning tonic at tick 7680. These failures apply to one narrowly defined edit. They do not exclude a different prior fingering, preparation or voicing.

[Raw joins, recorded refusals and physical checks](gaps.json) come from the [post-panel probe](gaps.py). It replays the six affected requests in R034, checks the original MIDI hash and examines the saved raw contacts from both hands. The physical test uses copies of the timing data. It does not alter the player, committed performances or original reports.

```sh
.venv/bin/python -IB pretrain/round034/stress/gaps.py
```
