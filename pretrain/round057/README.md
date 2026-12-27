# R057 · Can the hands realize the predicted pulse?

**Keep R056's pulse chooser.** Providing a dotted quarter of motion and changing how the sampler weights rhythms improved matches to the current forecast. Neither panel improved the beat alignment of bars with equal numbers of attacks. An organ cadence changed direction on the new material. These three trial builds remain outside the ordinary player.

[Plan](PLAN.md) · [Results and inputs](results.json) · [Fresh panel](transfer/README.md) · [History check](history/README.md) · [Separate study of alternating sweeps](brush/README.md)

A pulse can offer many different finger paths with the same rhythm. In one arm, add opening and closing windows of one dotted quarter, keeping the actual dissonance and contact guards. In another, mix half the original total probability for each available rhythm with half the R056 forecast restricted to available classes. Preserve the relative odds of different realizations of that rhythm. The other two arms combine both changes or retain the original. No weights were fitted. Fixed seeds reproduce each performance. Inserting options can move existing options to different random draws.

## Heard attacks

Each row covers six bass lines played on harpsichord and organ in two meters. The old panel comes from R054. The new lines were screened against 268 prior shapes. Every quarter lasts 750 ms. Count fresh upper strikes in the complete 6/8 reading. For a selected division with a complete containing pulse, compare that pulse's decoded attack class with the model's most likely class. For the last columns compare 6/8 with 3/4 at the same seed using the [R056 bar measure](../round056/accent/README.md), averaging by bass line. Positive values favor two groups in 6/8 relative to three in 3/4.

| Lines | Treatment | Upper strikes | Forecast matches | Even triples heard / forecast | All bars | Matched bars, changed / eligible | Matched score |
|---|---|---:|---:|---:|---:|---:|---:|
| Known | R056 | 984 | 10/51 | 0/17 | +.0111 | 13/48 | −.0038 |
| Known | Windows | 978 | 8/50 | 0/15 | +.0106 | 14/41 | −.0263 |
| Known | Balance | 960 | 14/47 | 1/16 | −.0033 | 15/49 | −.0109 |
| Known | Both | 952 | 13/49 | 4/15 | +.0267 | 15/30 | −.0057 |
| Fresh | R056 | 966 | 16/60 | 0/16 | −.0051 | 13/56 | +.0060 |
| Fresh | Windows | 958 | 18/58 | 0/16 | −.0300 | 15/52 | +.0156 |
| Fresh | Balance | 942 | 24/61 | 0/15 | +.0118 | 9/50 | +.0014 |
| Fresh | Both | 948 | 21/60 | 0/16 | −.0246 | 8/47 | −.0032 |

The combined known score over all bars had a one-sided line sign test of .047. Matching attack counts changed that to .750. The fresh scores gave .906 and .625 respectively. Sets of eligible bars vary. The [follow-up](history/README.md) matches the same division, pulse boundary and preceding contacts in all arms. On the fresh panel all four matched the exact same six of twenty forecasts. The main count includes partly elapsed pulses and two R056 choices previously excluded from the [proposal audit](../round056/accent/README.md) for ambiguous retries. Thus the known R056 triple denominator is 17 here and 16 in that audit.

All 192 calls played. The three experimental arms preserved every 3/4 schedule, finger and MIDI byte. No clock or written bass attack changed relative to the same meter baseline. All required seventh joins and actual promised entries passed. At known index 23 the extra windows alone lost B4–A4. On fresh organ index 15 the combined treatment replaced E5–F5 by G5–F5. The change still reached F5. It failed the predeclared requirement to retain the same motion. No listening test or promotion follows.

## Reproduce

The [builder](build.py) works from the pinned R056 archive. Run the [transfer checks](transfer/README.md) first. The private decoded schedules and archives stay under local/round057. The comparison also tests the probability mixture for masking, normalization, class balance, within-class odds and reordering.

~~~sh
D=pretrain/round057
Y=.venv/bin/python
$Y -IB "$D/build.py"
for arm in baseline windows balance both
do
    for test in known fresh
    do
        $Y -IB "$D/run.py" "$arm" "$test"
    done
done
$Y -IB "$D/compare.py"
$Y -IB "$D/history/check.py"
$Y -IB "$D/brush/measure.py"
~~~
