# Renewing an upper key across a bass change

**Do not turn a barline into an automatic reattack.** At the landmark 150 ms before a verified bass change, 8,819 common-key opportunities across 5,414 joins yielded 2,114 new attacks, 5,132 holds and 1,573 releases. Renewals include 671 anticipations and two multiple attacks. None had less than 8 ms of key clearance. These are 268 written positions across five works, seven players and 175 takes. Works 004 and 005 are held out of estimation here but exposed in prior rounds.

A key admitted by both realized bass interval dictionaries was physically down at the landmark. The dictionary includes octave doubling. A fresh same-key strike through +160 ms takes priority, otherwise distinguish a sustained key at +90 ms from silence on that key. Timing is relative to the new bass. All future release information is hidden from predictors. See [plan](PLAN.md) and [results](results.json) for coverage, exclusions, separate player losses, observed and forecast class rates, calibration bins, horizon sensitivity and controls.

| Forecast | 004 log loss | 005 log loss |
|---|---:|---:|
| Constant | .9976 | .9425 |
| Written | .9515 | .8709 |
| Written and visible hand | .9787 | .8823 |
| Add recent observations | .9545 | .8679 |
| Add phase to both | .9285 | .8619 |
| Shift phase by one denominator unit | .9367 | .8650 |
| Shuffle phase within take and written durations | .9471 | .8734 |
| Phase and hand without recent observations | .9611 | .8810 |

Lower is better. Each work averages equally across players, takes, joins and keys within joins. Recent observations improve over a weak visible-hand model for 6/7 and 5/7 players. The [research weights](history59.json) cover only that contrast. History still loses to written on 004, and on both after removing the test musician's other works. The phase advantage persists at +120 and +220 ms and beats both wrong-phase conditions, but on 005 reverses after musician exclusion (.9173 versus .9163) and for manually aligned takes (.9093 versus .9060). On 005 it predicts 29.4% fresh strikes against 22.4% observed. On 004 it predicts 13.7% release against 20.0% observed. Phase and local renewal are useful diagnostics. No component passed all the comparisons needed to justify an ordinary choice.

The profile uses up to eight previously closed windows. For each prior join, average the renewed and held indicators over its eligible keys. Add two uniform three-class pseudo-observations. The current landmark uses the planned next bass clock and never an observed future pace. Training does require verified consecutive intervals and censors 48 otherwise eligible joins too close to the next attack. A common class inferred from a figure may be wrong. This is evidence about key presses, without annotated fingering, executed voice identity, harmonic permission to release a tie, or an acoustic audibility test.

Run `.venv/bin/python -IB pretrain/round059/contacts/fit.py`, then `.venv/bin/python -IB pretrain/round059/contacts/check.py`. All descriptors remain in memory. Derived aggregates and research coefficients use ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). See [credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt).
