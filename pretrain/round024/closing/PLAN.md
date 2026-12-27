# R024 · How early can the hands hear the ending?

```text
Can a keyboard player begin to make room two bass intervals before a
final arrival? Use the meter the score actually gives, and the tempo
already committed by the hands. Show me the same figure returning
for another pass and reaching a last note. Do not broaden a return
because it looks like an ending. Can I hear this early change without
counting the last note's ringing time, or timing the same approach twice?
```

## Target and evidence before fitting

R022 found worse prediction of written upper attacks in early preparation, despite an advantage near some arrivals. Here the target is timing of a measured bass interval leading to another verified onset. Final ringing time has no following onset. Estimate **log seconds per written quarter relative to the median of up to eight previous contiguous measured intervals**, requiring at least three. Reset after written silence, an unmatched anchor or a missing interval. The current bass is the final available attack. Only preceding periods and written features can be read. The phase is computed from the actual complete score length. Neither surviving anchor count nor a performance median can supply that length.

Use the existing MR05 ACoRD anchored intervals including split figures, one per physical bass interval. Fit 001–003 and freeze before evaluating the two previously studied works 004 and 005 separately. Seven musicians each play five takes per composition. These are five terminal sites. Count takes and independent works separately. Report manual alignment and leave-player-out sensitivities, earlier rest boundaries, repeated written material and missing prefixes. ACoRD has no notated repeats in these five bass parts. There is no repeated-versus-last human target here. Recurrences can be controls, and the generated repeated player can test that only a real final goal responds. Supplement with a separate timing-only check on existing aligned ASAP Bach annotations, grouped by BWV. Their final annotated pulse is a proxy in modern piano playing and may be after the final attack. Keep these separate from harpsichord fitting and claims.

## Fixed design

* Compare the local median, frozen R024 tempo12 clock component evaluated with prefix-relative normalization, a learned causal clock with written duration, a grouped meter clock, and an ending residual on the grouped clock. Fit clocks only on positions three or more intervals from the end. Use ridge 8 on slopes, .1 on intercept, Huber threshold .12, ten reweightings. Normalize weights equally by work, player within work and retained observations per player. Features include the preceding three log periods and mean over the previous four, neighboring written values, and pulse strength. No player ID. Measure all held examples without clipping the target.
* Estimate one robust signed residual per phase on training, with one extra zero-valued work for shrinkage and ±.12 bounds. Preparation is distance two to the final onset, approach distance one. Controls omit preparation, place the same offsets two events early, or apply the same profile to repeated written figures. Avoid adding two simultaneous slowdowns at the approach. The isolated candidate for a player is the **preparation** correction only.
* Report log-period MAE, signed errors, empirical coverage of ± the training 80th absolute residual percentile and work/player reversals. Require a positive preparation correction, lower mean absolute error at distance two on each held work versus the grouped clock and prefix median, a majority of evaluable musicians improving per work, and a pooled gain with each evaluation musician removed from training. Require at least four players at that site per work. Separately describe the approach, calibration and external transfer reversals. A weak result stays diagnostic. No search over onset distance, seeds or coefficients.
* The portable pure observer should work on the shared model's written bass and proposed meter with no history from future decisions. For emitted readings, compare at least two repeat layouts, a separate finish, numerically equal bar lengths with distinct pulse groupings, the A♭ variants and 3.12. Check actual MIDI clocks through the existing ledger. Do not change the package, inferred tonus, registered voices, hand model or onsets. An offline suggestion has no listening or release status.
