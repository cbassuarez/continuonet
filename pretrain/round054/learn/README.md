# Does earlier playing predict a new rising grip?

[Protocol](../PLAN.md) · [Fit and held scores](results.json) · [Signed coefficients](touch54.json) · [Independent comparison](../transfer/README.md)

Fit on 1,139 three-key openings identified in ACoRD works 001–003. Reserve 318 observations from 004 and 377 from 005. Older history adds the amount, incidence of rising grips and width heard five through sixteen bass positions ago. These positions can be missing. The closer four, meter, register, gaps, bass, duration and recent pulse stay available. Average the observations equally by work, player, take and observation within take.

| Work | Recent / long loss | Recent / long Brier | Players improving | Eligible count | Eligible loss |
|---|---|---|---:|---:|---|
| 004 | .5503 / .5464 | .1864 / .1846 | 5/7 | 40 | .7129 / .7285 |
| 005 | .5278 / .5191 | .1746 / .1708 | 7/7 | 85 | .5556 / .5228 |

The aggregate gain persists under musician exclusion. On 004 the gain reverses in the subset where older events are actually observed and again among entries with enough time to rise and a lowest-key attack. Excluding the tested musician on that subset still loses slightly. Replacing history by another take gives a better score there. The existing four-class predictor also has better aggregate scores. No change to the ordinary player's opening decision.

A signed byte per slope with one scale and floating-point intercept changes no sampled choices or majority predictions across these splits at the tested draws. Maximum held probability error is below .00159. The fit reloads the saved coefficients and checks inference against every quantized reference probability to absolute tolerance 1e-14. This test covers inference weights only.

Run `.venv/bin/python -IB pretrain/round054/learn/fit.py` from the repository root with the existing R048 inputs and R053 archive.
