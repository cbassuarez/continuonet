# Opening two keys around a held one

**Keep automatic sweeps around a held inner key off.** Among 111 eligible held-out openings with that key still sounding, three rose, none fell and 108 were compact. Where the earlier inner key instead released too soon, 11 of 30 pairs rose. This distinction materially changes the evidence. A held key supplies no new attack.

Longer history helped across the broad dyad population. The most useful evidence came from other dyads. Adding the player's three-key history was inconsistent. The forecasts overestimated rising around an inner hold and failed the order controls.

## What was counted

[Plan](PLAN.md) · [inventory](inventory.json) · [sensitivity protocol](SENSITIVITY.md) · [held results](metrics.json)

Use the same 175 ACoRD performances of five works by seven musicians as the [three-key analysis](../../round022/gesture/README.md). The extractor independently recovers all 5,706 R022 three-key groups, including exact contact indices, classes, widths and causal tempo estimates. The dyads occupy other windows. They add **zero independent performances**.

From 16,122 valid bass intervals, 4,067 had exactly two candidate upper attacks. Reject 26 with repeated pitches or excessive width and 46 without 32 ms of overlap. A further 1,882 included an attack before the bass. Those belong only to the inventory and timing sensitivity check. The remaining 2,113 occupy 428 written positions in 165 takes. MIDI gives no explicit hand or intention label.

Use exact bass anchors and keys no lower than MIDI 48 or three semitones above the bass, whichever is higher. Count upper attacks from 60 ms early to 240 ms late, at least 61 ms before the next bass. The main forecast assumes that both planned fresh keys enter at or after the bass. Pitches must be distinct within an octave. A gap below 48 ms is compact. Otherwise the earlier key determines the direction. A pair cannot have the irregular middle attack of a three-key grip.

An incoming upper contact starts before the fresh window and is still down at the bass. The exact inner group has only one such contact, strictly between the two fresh pitches and still sounding 32 ms past the second attack. The release group has the same starting position but misses that threshold. Other includes outer or multiple incoming keys. Future release and attack order are outcomes. Neither enters the current forecast.

| Group | Train 001–003, compact / up / down | Held 004–005, compact / up / down |
|---|---:|---:|
| No incoming upper key | 320 / 79 / 4 | 267 / 78 / 3 |
| Exact inner hold | 80 / 6 / 2 | 108 / 3 / 0 |
| Inner key released early | 15 / 18 / 2 | 19 / 11 / 0 |
| Other incoming keys | 387 / 175 / 16 | 287 / 217 / 16 |
| All | 802 / 278 / 24 | 681 / 309 / 19 |

The six training rises over a hold came from two people. Both descents also came from just two people. Test work 004 had 29 exact holds, below the planned 30. The 111 held-test groups cover only 59 written positions in 32 takes. Requiring the inner key to last 80 ms past the second attack retained just one held-test rise. Counting anticipations separately with 32 ms joint sound past the later of the second attack and bass found 312 more compact groups and four more rises across all works. The support failure survives both checks. A slow second attack itself leaves more time for the prior key to lift. These conditional counts cannot establish intent.

## Does a past spread predict another?

The forecast sees written duration, strong beat, median quarter period over the preceding six consecutive valid intervals, unordered current pitches, distance from the bass, and occupancy at the bass. At a gap the clock falls back to .7 s per quarter. Each observed opening enters history once, after completion. No identity or other take enters the normal forecast. Summary features use counts, rates and widths with three neutral observations. The three-key stream retains the irregular class. The model is three-way multinomial ridge with a fixed .005 slope penalty.

Equal weight goes to each work, then musician, then observed take and finally opportunity. Subsets recompute the weights. The same held works have been seen in earlier studies. Each excluded-musician fold trains only on the other six people in 001–003. Earlier observations by the test performer are available within their current take. Lower log loss in nats is better.

| Context | All 004 | All 005 | Excluded musician, pooled | Inner 004 | Inner 005 | Inner excluded, pooled |
|---|---:|---:|---:|---:|---:|---:|
| Fixed | .844 | .636 | .793 | .517 | .377 | .457 |
| Clock | .770 | .619 | .728 | .484 | .420 | .465 |
| Clock and current notes | .706 | .618 | .730 | .424 | .412 | .461 |
| Last pair within four positions | .677 | .629 | .726 | .408 | .463 | .457 |
| Recent pairs | .677 | .628 | .727 | .408 | .462 | .456 |
| Whole pair history | .611 | .577 | .654 | .345 | .385 | .361 |
| Only three-key history | .738 | .598 | .761 | .383 | .458 | .470 |
| Both streams, recent | .683 | .620 | .725 | .376 | .466 | .440 |
| Both streams, full | .636 | .559 | .688 | .325 | .409 | .373 |
| Full, three-key stream hidden | .624 | .533 | .667 | .274 | .279 | .292 |
| Full, prior directions reversed | .647 | .538 | .682 | .271 | .303 | .295 |
| Full, different musician | .797 | .645 | .787 | .306 | .392 | .383 |

* Full history beat current notes in 5/7 and 6/7 musicians across all pairs. Removing groups at least eight bass events back raised overall test loss from .636 to .649 and .559 to .589. On actual inner holds this removal lowered both errors. Across manually aligned groups the combined clock and history beat the note model in both works, though these rows include every type of dyad.
* Hiding the three-key stream from the trained combined model helped in both works. Reversing earlier directions while preserving widths improved both inner-hold results. Even a different musician's earlier history at the same work, take number and prior indices did better there. Another take by the same player improved the broad 005 result from .559 to .528. A take-specific directional effect remains unestablished.
* For exact inner holds, the weighted observed rising rates were .167 and .014. Combined predictions averaged .326 and .280. These weights differ from raw proportions because of the small, uneven player samples. Ten-bin calibration errors conditional on compact or rising were .236 and .284. On 005 the three-class Brier score worsened from .234 with notes to .249 with combined history. In the broad population conditional errors were .123 and .118, also above the .10 gate. No test descents over a hold means calibration alone cannot establish their support.

## Portable diagnostic

Keep [pairs25.py](pairs25.py) beside [pairs25.json](pairs25.json). The standard-library observer returns probabilities and always sets `automatic=False`. It never edits MIDI. It answers a conditional question about timing when two planned contacts are known. It cannot decide whether an opening is permitted or whether to release another voice.

```python
from pretrain.round025.pairs import pairs25

result = pairs25.predict(bass, planned_keys, incoming, quarters, prior_seconds_per_quarter,
                         strong, event, past)
observed = pairs25.observe(bass, seconds, upper_contacts)
if observed and not observed['early']:
    past.append((event, 2, observed['kind'], observed['width']))
```

Supply non-bass contacts as pitch, onset and release in seconds relative to the bass, including earlier sounding keys. Use actual resolved contacts from the same take. Store one tuple per earlier event. For a completed R022 three-key observation use count 3 with its own class and width. Never append speculative proposals. The observer rejects malformed, repeated, unsupported-width or non-overlapping groups. Incoming occupancy at prediction time cannot be derived from future releases.

[Read-only R024 replay](replay.json) covers 28 readings with 1,592 contacts, 232 bass events, 64 three-key groups and 76 observed pairs. All readings passed and retained their MIDI. Thirteen of the 21 apparent inner-hold pairs descended. Eleven of those thirteen occupied a barred slot and eleven involved a non-placement contact, with overlapping reasons. None of the 21 passed the uncomplicated-placement screen. Only three other pairs passed it. The generated downward patterns are poor candidates for automatic retiming. No additional sweep or user comparison was staged.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round025/pairs
.venv/bin/python -IB "$D/extract.py"
.venv/bin/python -IB "$D/learn.py" fit
.venv/bin/python -IB "$D/learn.py" evaluate
.venv/bin/python -IB "$D/replay.py"
.venv/bin/python -IB "$D/test_pairs.py"
```

The checks reconstruct held log losses from the saved public predictor, verify the no-future boundary, reverse attack order and distinguish releases, extra keys and overlap. The local inputs are attributed to Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr., [ACoRD](https://hdl.handle.net/11234/1-5963), 2025. This adaptation extracts timing and occupancy statistics and fits conditional weights. See [credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). No recordings or extracted performances are distributed.
