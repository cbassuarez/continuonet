# How much earlier playing can a small network use?

**Sixteen units improved both held works.** An 8-bit version of the fitted correction kept every sampled choice on those works and every tested MIDI result. The best explanation includes sustained timing and written rhythm. The results give weaker evidence for remembering the order of earlier ornaments. Keep this model in the experiment.

[Initial plan](PLAN.md) · [Main results and learning curves](results.json) · [Further controls](CONTROLS.md) · [Measurements](controls.json) · [Playing test](PLAY.md) · [Whole-player outcomes](playback.json)

## What the model learns

The targets are actual fresh upper attacks in the central part of an aligned bass interval, with the same time and pitch criteria as [R025](../../round025/returns/README.md). This includes ordinary movement or broken chords. We require four contiguous preceding single-figure events. A missing or multi-figure event clears the recurrent state. Training has 5,712 targets at 196 written sites on works 1–3. Development has 957 targets at 36 sites on work 4 and test has 1,917 targets at 67 sites on work 5. All 3,887 R025 matching pairs reconcile by index, label, earlier bit and recent history. Only 32 of 35 takes on work 4 supply supervised rows. The same seven musicians and the same works have been studied previously.

Give equal weight to work, musician and eligible interval within that musician in order. The recent regression sees duration, metrical position, actual preceding pace and the previous four activity flags. The summary adds the earlier activity rate, its duration interaction, the presence of a written match and the earlier bit centered at .5. Fit the regression first and keep it fixed. The recurrence predicts an offset to its log odds. The current input enters the state **after** prediction. The five inputs are the centered activity bit, log quarter duration, downbeat, pulse and the log of the realized quarter period in seconds. A sigmoid gate controls the step towards a tanh candidate that sees the previous state. Neither performer nor work identifiers enter a prediction.

The 16-unit primary model required 432 additional coefficients. Widths 4 and 64 use 60 and 4,800 respectively. The development-best width was 4. Each variant used at most 100 full-batch Adam steps with the same seed, .02 learning rate and .001 penalty. Development-selected steps were 35, 15 and 40 at widths 4, 16 and 64. With backward truncation the forward state remains intact. Central differences with frozen boundary states agree to within 1.85 × 10⁻¹¹. The backward rounding trial rounds output errors, recurrent adjoints and accumulated parameter gradients to signed eight-bit levels. Optimizer state stays double throughout.

| Mean log loss in nats | Work 4 | Work 5 | Matched 4 | Matched 5 |
|---|---:|---:|---:|---:|
| Recent | .59936 | .52832 | .61121 | .50311 |
| Summary | .54128 | .48923 | .55136 | .44289 |
| Width 4 | .46441 | .46650 | .49042 | .41566 |
| Width 16 | .46947 | .46560 | .49641 | .41318 |
| Width 64 | .48129 | .46921 | .50285 | .41659 |
| Detach every 8 | .48955 | .47287 | .50680 | .42111 |
| Detach every 16 | .47282 | .46940 | .49146 | .41497 |
| Float32 math | .46947 | .46560 | .49641 | .41318 |
| Rounded backward signals | .47740 | .47073 | .50009 | .41782 |
| Stored 8-bit | .46949 | .46559 | .49652 | .41318 |
| Stored 4-bit | .47349 | .46870 | .50012 | .41563 |

The 16-unit correction beats the summary in a majority of players and lowers five-bin calibration error from .1544 to .1114 and from .1024 to .0817. With individual musicians omitted from fitting, the held gain averages .06785 and .02666 over players. Five of seven players benefit on each work.

## Does it need the actual playing?

Restarting exactly four observations earlier raises loss to .51103 and .47468. Replacing just the earlier state by one from another take of the same musician at the same position raises paired loss from .46293 to .46537 and .47104 to .47198. Reversing earlier observations before the last four slightly **improves** both results. Keeping timing and written information but neutralizing recurrent activity gives .47045 and .45875. Keeping activity alone gives .54935 and .51217. The summary is identical in these tests, so the latter comparisons concern only the correction. An earlier state is helpful, but chronology and exact activity have not earned automatic control.

## Precision and the actual hand

The weights occupy 3,456 bytes in double, 464 as signed bytes with one float64 scale per matrix and 248 as packed signed nibbles with scales. These counts exclude the static regression, container, labels and allocation overhead. They expand to double for multiplication. End-to-end single-stream NumPy scoring in the harness is around four microseconds per step after unpacking. It excludes extraction and the keyboard search. No integer-kernel acceleration was tested. The [independent scalar implementation](track26.py) reads [quantized values](weights.json) and agrees to within 1e-10. Against full precision, 8-bit storage changed zero modal labels and zero shared-threshold draws on 2,874 held rows. Four bits changed 13 modal labels and 15 draws. Lower precision in the backward pass changed the fitted model more than 8-bit storage alone.

The 64 [player exercises](playback.py) supply 239 eligible distances at 175 distinct positions. One event can admit both distances. Sixteen possible branch changes and two stable controls were replayed across four arms at the original clock. An explicit intervention transfers half the correction from plain to ornament at the existing optional gate. This is an editorial use of a statistical offset. No training against generated performances occurred.

| State | Same MIDI | Strictly retained change | Of those, central activity changed | Withheld |
|---|---:|---:|---:|---:|
| Whole prefix | 2 | 11 | 4 | 5 |
| Last four | 13 | 3 | 0 | 2 |
| Neutral activity | 11 | 4 | 1 | 3 |
| Whole prefix, 8-bit | 2 | 11 | 4 | 5 |

The 8-bit result matched every MIDI fingerprint, including the five that failed the physical comparison. At seed 25137, event 20, the full state changes two early attacks into five reaching 562 ms. The four-event and neutral-activity arms keep the original reading. At seed 25133 the neutral arm also gets the seven-attack result. That example alone cannot attribute a recurrent effect specifically to upper-hand activity. These were offline offers at one position within the R026 reader, with the original preceding sound, earlier releases and fingers, tempo, entire left hand and voicings through the target held fixed on acceptance. The shipped research archive contains no active recurrent correction.

## Reproduce

Use the authorized [ACoRD inputs](../../../player/SOURCES.md) and [license](../../../player/ACoRD-LICENSE.txt). Rebuild R025 returns first. Outputs under local/round026/sequence hold model arrays and compact decision traces. No source performance files are bundled.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round026/sequence
.venv/bin/python -IB "$D/run.py"
.venv/bin/python -IB "$D/controls.py"
.venv/bin/python -IB "$D/playback.py" local/round026/player-536b00dd570f
~~~
