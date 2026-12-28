# Timing a return by a third

## Follow-up design

I want to reduce excess probability on a 3:1 for a one-quarter third and return while preserving the existing metrical order and nonzero alternatives. The earlier [attack study](ATTACKS.md) already showed that all the exact returns in this sample are even, including the five reserved groups. This follow-up uses the same splits for a diagnostic. Those groups cannot serve as fresh confirmation or test recovery of a dotted return.

Fit additive log-odds corrections to the general phase model, first on later thirds outside the exact returns, then on exact returns alone. Share a single normal prior precision across the two levels. The exact returns alone cannot identify useful regularization because they have only one label. Select precision from 0.125, 0.25, 0.5, 1, 2, 4, 8, 16 and infinity, with ties favoring stronger regularization. Use only training non-return thirds for selection, leaving a whole collection out at a time. Within each fit, construct the offset for each training title from the other available collections. Give each title one unit of mass. Compare title- and collection-balanced log loss. Keep the prior experiment intact.

Compare with phase alone, a broad third adjustment without the return correction, and constants for general pairs, all thirds and exact returns with a half-title prior per outcome. Include the frequency of dotted general pairs at each eligible placement as an applicability check. Report every represented collection. If the two-level fit fails to improve on the phase, broad and constant controls on the returns, keep it out. Even if it wins, require a separate listening decision and fresh material with examples of both outcomes for a historical rate claim.

## Result

**Withhold the correction.** In all five reserved collections the candidate improved on phase and the single broad adjustment for exact returns. A constant computed from the ten training titles with exact returns scored better on average. Its 4.55% comes entirely from smoothing. One should not read this as evidence that a player should dot one return in twenty-two.

Mean negative log probability in nats gives each title equal mass within its collection and each represented collection equal mass. Smaller is better. The broad third adjustment fits all thirds together. The candidate applies the parent adjustment alone to other thirds and adds the second adjustment only to exact returns.

| Held window | Dotted / total | Phase | Pair constant | Third constant | Return constant | Broad adjustment | Candidate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact returns | 0/12 | .36479 | .26384 | .04966 | **.04652** | .08164 | .05331 |
| Other thirds | 6/92 | .44379 | .36364 | **.29779** | .30023 | .34330 | .34091 |
| All thirds | 6/104 | .45101 | .36364 | **.29779** | .30023 | .34489 | .33943 |

| Exact returns | Windows | Phase | Broad adjustment | Return constant | Candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| c11 | 1 | .45986 | .10095 | .04652 | .06573 |
| c12 | 1 | .15730 | .03052 | .04652 | .01963 |
| c13 | 4 | .20605 | .04597 | .04652 | .03001 |
| c14 | 4 | .61475 | .14367 | .04652 | .09423 |
| Parnasse | 2 | .38602 | .08710 | .04652 | .05693 |

For all thirds together, c11 is the exception to improvement over phase. Five of its thirteen examples are dotted and the loss rises from .89992 to 1.01971. The remaining four collections have one dotted example among them. Penalizing this pattern across a whole repertoire would obscure that reversal.

## Fit and interpretation

Only the 259 non-return thirds across 50 training titles chose the precision. Six are dotted. The eleven training folds preferred 0.5 with loss .19719, compared with .19829 at 1, .19816 at 0.25 and .28962 without a correction. The precision is shared by the two offsets. The second fit has 26 exact returns across ten titles, all even. At each stage the loss summed across titles plus half the precision times the squared log-odds adjustment is minimized by 48 bisection steps on its derivative. The fixed constants average each title's observed rate, adding half a title for each outcome.

For the diagnostic, `p` is the existing four-level forecast for the **start** of the final quarter. The parent log-odds shift is −1.4528971942934845 and the exact-return shift is a further −0.6981746153243762. The combined formula is `q = p / (p + (1-p) * exp(2.1510718096178607))`. This retains the order of metrical placements. The single broad adjustment is −1.704071165768994.

In 4/4 at a later beat, 278 of 604 ordinary one-quarter pairs in the two-option table are dotted. The phase forecast of 45.92% falls to 8.99% for an exact return under this candidate. All seven training and six held returns there were equal. At a half-beat displacement the same model moves 0.096% to 0.011%. There was only one matching held return there and none in training. These estimates exhibit the model's behavior. The samples cannot establish the true size of a metrical difference between returns.

## Reproduce

Run `.venv/bin/python -IB pretrain/instrument_practice/fit_third_timing.py` from the checkout. [The script](fit_third_timing.py) reuses [the attack study's extraction and current-table check](fit_attacks.py). [The aggregate output](third_timing.json) includes the training grid, coefficients, matched placements, collection losses and input SHA-256 digests. The training fit is serialized and loaded before extracting the reserved cases. The same prepared MR05 upper scores, split and [source terms](ATTACKS.md#reproduce) apply. No performed timing, additional source rows or playback weights enter this follow-up beyond the read-only incumbent counts.
