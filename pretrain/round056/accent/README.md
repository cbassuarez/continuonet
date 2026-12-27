# What reaches the ear?

The player changes its notes at fixed tempo, but the changes do not yet give reliable evidence of stronger two-beat grouping in 6/8. A pulse can be correctly observed without being emphasized.

[Plan](PLAN.md) · [Check](check.py) · [Results by bar](results.json) · [Proposals and actual notes](reach.py)

The independent score check found a positive +.441 difference between meters across supported upper attack counts of 2, 4, 5 and 6. This check is exploratory. The paired native readings use six original lines with both instruments and the same quarter tempo throughout. Each bar receives a score from the relative alignment of fresh upper attacks with the interior halves and thirds. The two instruments are grouped by bass line for the sign flip. Positive differences favor the expected grouping.

| 6/8 minus 3/4 | Eligible bars | All, mean | Matched-count bars | Changed matched bars | Matched mean | One-sided p |
|---|---:|---:|---:|---:|---:|---:|
| R055 | 94 | −.0084 | 88 | 3 | +.0028 | .500 |
| Corrected clock and resolution rules | 92 | +.0386 | 44 | 11 | +.0029 | .250 |
| Plus pulse training | 93 | +.0111 | 48 | 13 | −.0038 | .531 |

The eligible bars differ across rows. In a separate within-6/8 comparison, the trained version and corrected control had 66 equal-count bars, 12 with changed attacks. The mean score difference was +.0023. These diagnostics ignore duration, accent by release, dissonance and melodic direction. Neither this comparison nor the [fresh-line occupancy test](../transfer/README.md) supports a claim of listener recognition.

## Where the forecast loses influence

Replay the same fixed readings while observing the original choice among legal divisions. Only count a row whose forecast and winning sequence match the final performance log unambiguously, with a complete first pulse. Require every emitted note and tempo to match the earlier uninstrumented reading. The [trained player](reach-candidate.json) has 127 forecasts over 172 slots. Of 66 selected divisions, 15 have a partial first pulse and two are untraced. Among the 49 remaining choices the most likely pulse class is available 23 times and selected ten times. All 49 selected classes match the subsequently heard first pulse.

In **16** of those choices the forecast favors three evenly spaced attacks. **Six** have such a candidate. **Zero** select it. The [grid control](reach-grid.json) favors that pattern only twice out of 46 complete choices. A likely source of the weak accent result is the available division vocabulary and its competition with other choices. Testing the same written figures with a dotted-quarter motion window and balancing the probability across rhythm classes would distinguish those explanations. The counts do not demand that the most probable class always win.

[Hear two 6/8 statements](../../../local/round056/continuonet-compound.wav) at 80 quarter notes per minute. First the corrected clock, then the trained predictor. The two-bar excerpts begin at 0 and 5.15 seconds. The B-flat bass in bar seven starts at 2.25 and 7.40 seconds. Both target bars have nine upper attack groups. This excerpt isolates the weights at the input. The earlier, audible history in each reading develops freely. Selection used the first qualifying bar in panel order. The site sampler uses the same 8-foot rank and gain throughout.
