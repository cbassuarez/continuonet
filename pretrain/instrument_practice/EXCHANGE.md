# When can a fifth return over a pedal?

## Decision before fitting

I want a late attack on a low fifth to trade places with an earlier chord member when the bass would otherwise disappear. Preserve the bass, inversion, number of strikes on each key, onset groups, pulse and exit. The [higher position trial](BALANCE.md#what-the-higher-hand-cost) lost support. This time I want to keep the position. One reason a switch could fail is that a key can still be ringing after a finger has lifted. A dry estimate cuts that sound off.

I can distinguish three decisions.

* Predict which key will be loudest after a return. Isolated key recordings, the room and the player's release give a direct check. Key age alone may explain the result. A good prediction of an isolated key can miss masking in a chord.
* Choose which two fingers can trade their places in time. The current hand supplies the opportunities. A simple earlier fifth is a rival to choosing by measured balance. It might take away the third, overemphasize the upper octave or cause an identical figure to repeat.
* Change the time of a return. A recorded rhythm could teach this but would also change its place in the meter. Leave that decision to the [timing study](MIDDLE.md) here.

First calibrate the release while holding placement fixed. Use the 51 keys of the installed harpsichord at their actual tuned rates, including the release recordings and room. Have the original player sound single notes of 375, 750, 1125, 1500, 2250, 3000 and 5000 ms. Measure stereo RMS before the common compressor in 100 ms windows every 25 ms. No performance or listener example supplies a label. The observation is energy in this particular sampler.

## Held-out lengths and recordings

Use the five lengths other than 1125 and 2250 as the per-key reference table, including the five-second recording while down. Predict levels from release through 700 ms after lift, floored at −80 dBFS. The 25 attack recordings and their matching releases each supply a family of nearby keys. Reserve every fifth family in ascending order, starting with the fifth, for evaluation. Keep all mapped keys of each family together. The test uses each reserved key's own calibration recordings at the five reference lengths. It asks about *new hold lengths on calibrated keys*. It cannot establish transfer to another instrument.

Pretrain a small ridge regression for the residual against linear interpolation in dB at the three interior lengths of the reference table. Leave each target length out when choosing its bracketing observations. Adapt once to errors in the first 175 ms of a release by adding a second copy of those observations, retaining equal family mass. Use a fixed ridge coefficient .001 on the mean loss, with feature units specified in code. Compare against log and power interpolation, a constant decay extrapolated from the held level, and a duration-label shuffle within key at fixed elapsed time with seed 731012. Keep held keys and lengths out of both fits. Require lower mean absolute error than both interpolation rules, analytic and shuffled on **each** held length and an average improvement over the initial fit in the early interval, with no average loss across all times. Otherwise stop this fit and use the measured dB interpolation alone. Report source reversals. Preserve the table and both results separately.

## Test on the reader

Use the paired R120 practice reader cb08837e124b on 65445 as parent. A free low fifth in a stable 5/3 whose bass will last at least two quarters can exchange a scheduled return with an earlier free third or octave. Leave every other attack intact. Preserve the time each moving finger has to reset, the key holding underneath, ties, masks, the complete finger assignments outside the proposed exchange, and the whole clock. Require less estimated time with the fifth above the low bass at 12 dB, with no net loss of three-role balance or increase of any weak role over the affected time. Limit the final hand solver to two proposals and one exchange per reading. All other outcomes play the original schedule, at its original seed. Compare an age-only order, a gated dry estimate and the new room estimate on the same candidate pool. Count a withdrawal as unchanged.

Use new exercise seeds 73830–73859 in at least five keys at all four amounts. Include Off, altered figures and explicit protections. Preserve 73860–73899 for separate viol and return checks. Exclude the earlier studies, reported five-D case, references, saved examples and all post-training families and seeds 841000–859999 from fitting and selection. Check the first issued change by seed and amount, plus the four amounts on 71111 after freezing, through the room and saved take. Report adverse results and compare low bass with combined octaves separately. Keep all trials optional.

## What reached the player

[The calibration](../../dev/practice/low_fifth_keys.mjs) captured 357 isolated sounds at the input to the common compressor from the same recorded bank, tuned mapping, releases and five room sends as the paired player. The 25 attack families each have a distinct release family. Keys 58 and 59 use attack 58 and release 59. I checked the actual associations, including this exception. The [bounded fit](fit_exchange.py) has 3,567 training rows on 41 keys and 580 test rows on ten keys from five different recordings. The 100 ms windows overlap. They are not independent trials.

| Mean absolute error in dB | 1,125 ms | 2,250 ms |
| --- | ---: | ---: |
| dB interpolation | 1.044 | 0.754 |
| Power interpolation | 2.372 | 1.540 |
| Fixed exponential | 6.636 | 7.918 |
| Initial fit | 0.826 | 1.373 |
| Early-release adaptation | 0.831 | 1.386 |
| Shuffled durations | 2.933 | 4.416 |

[Source results and weights](../../local/instrument_practice/low_fifth/fit.json) show the reversal. The adapted predictor improved on dB interpolation for recordings 64, 74 and 84 at 1,125 ms and for 54 and 64 at 2,250 ms. The largest reversal, on 84, went from a 0.58 dB improvement to 2.74 dB more error. At 2,250 ms the early error also increased from 1.401 to 1.420 dB after adaptation. **Keep both fits out of the player.** The deployed practice table interpolates recorded levels. It clamps hold lengths to 375–5,000 ms, caps the down curve at the last uncontaminated 4,950 ms observation, and stops estimating at 700 ms after release or 5,700 ms after the strike. For long hosts this is a limitation. The room recordings are the independent check on the projection.

The [native panel](../../local/instrument_practice/low_fifth/cases/a291f1e1582c-comparison.json) includes 120 active requests and 90 controls. All 210 issued at the requested seeds in the parent and each of four arms. Of 145 physical possibilities across 49 active readings, room ranking nominated five and issued four. Three were in opening pedals and one on a later IV. Two of the altered-figure controls changed on distant 5/3s. The altered notes and their immediate neighbors stayed fixed. Off and explicit light controls were identical.

| Opening pedals only, estimated seconds saved on net | Age | Dry | Room |
| --- | ---: | ---: | ---: |
| Low fifth over actual bass | −1.725 | 3.500 | 1.750 |
| Fifth over both roots combined | −3.025 | −0.050 | 0.000 |

[Listen to the first change, over F3](../../local/instrument_practice/low_fifth/room/73830-active-100-pair.wav) and [the first changed opening pedal, G minor](../../local/instrument_practice/low_fifth/room/73834-active-100-pair.wav). Each pair begins with the parent, then the trial at 6.6 seconds. [Playback links](../../local/instrument_practice/low_fifth/room/urls.md) and [actual room windows](../../local/instrument_practice/low_fifth/room/summary.json) cover all four changed slots, including the IV. At 12 dB, low-fifth excess fell from 18.700 to 16.200 s, excess over both roots fell from 0.775 to 0.725 s and three-tone balance rose from 21.575 to 23.000 s. At 9 dB, low-fifth excess grew by 0.500 s and excess over both roots by 0.550 s. In 73855 the fifth dominated each root considered separately for an additional 0.575 s. Contact changes in this reading extended 936 ms into the next bass. The shared gain calculation and physical withdrawal checks do not establish a listening preference.

The [guard tests](../../dev/practice/exchange_check.py) exposed a missing final action check and an unhandled optional estimate failure. The guarded version verifies the physical keys, actual actions and native evidence before issuing. It returns the original performance on estimation or verification failure. [All 840 arm rows](../../local/instrument_practice/low_fifth/cases/a291f1e1582c-vs-daf4f6b448be.json) reproduced the first trial exactly. [Two forced failures and mutation suites](../../local/instrument_practice/low_fifth/guards.json) exercise the safeguards.

[The reported five-D air](../../local/instrument_practice/balance/oriented/56759/summary.json) retained every contact through actual Play and saved replay at Off, Sparse, Moderate, Rich and Florid. At 12 dB, A3 still dominated D3 for 3.550 s in Rich and 6.275 s in Florid. **Do not promote the exchange.** Compare a separate, [metered repetition of the bass](RESOUND.md).

## Reproduce

Use the [paired exports](BALANCE.md) through CONTINUONET_PAIRED. The isolated key collector expects an empty output target to prevent replacing the calibration. The native checks use one CPU thread per process. For the archived browser checks, keep the verified original mounts on 65445 and 56759.

~~~sh
node dev/practice/low_fifth_keys.mjs
.venv/bin/python -IB pretrain/instrument_practice/fit_exchange.py
.venv/bin/python -IB dev/practice/exchange_cases.py seal
.venv/bin/python -IB dev/practice/exchange_cases.py issue paired
export CONTINUONET_EXCHANGE=1
for method in off age dry room
do
  .venv/bin/python -IB dev/practice/exchange_cases.py issue "$method" --session a291f1e1582c
done
.venv/bin/python -IB dev/practice/exchange_cases.py compare --session a291f1e1582c
.venv/bin/python -IB dev/practice/exchange_check.py --current
node dev/practice/balance_browser.mjs 56759 a291f1e1582c --oriented
.venv/bin/python -IB dev/practice/bass_wet.py 56759
node dev/practice/balance_browser.mjs 65445 cb08837e124b --exchange
node dev/practice/balance_browser.mjs 56759 a291f1e1582c --exchange
.venv/bin/python -IB dev/practice/exchange_wet.py
~~~
