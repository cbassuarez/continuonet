# R025 · Does the returning position move again?

**Keep this cue diagnostic.** The performed distribution assigns more activity to a place that moved last time. It improved held-work loss over the preceding four gestures in seven of seven players on work 5. On work 4 the same player's cue from a different take predicted slightly better. In written transfer, one Handel passacaille and one Buxtehude passacaglia reversed the gain. The activity of a performer or passage can explain part of the result. These data do not establish a preference for literal returns.

[Plan](PLAN.md) · [Follow-up plan](INTERVENTION.md) · [Portable module](returns25.py) · [Weights](returns25.json) · [Losses, calibration, support and gates](measurements.json) · [Portability and additional controls](checks.json)

## How to use the cue

At a bass attack, close the preceding observation from committed actions. Include only fresh right-hand strikes in the preceding span. A note held across the start supplies no strike. The observer uses a 20% to 80% window, excluding the right endpoint and the first 145 ms. A qualifying pitch must be at least MIDI 48 and four semitones above the bass. This detects activity inside a bass note, which can include slower spreads and ordinary voice leading. The flag does not identify a specific ornament, school or voice.

```python
import returns25

old = returns25.activity(48, 850, [(60, 10), (64, 24), (65, 375)])
recent = [0, 1, 0, 0]
active = returns25.predict(2, 0, 4, recent, old, 16, event=24)
hidden = returns25.predict(2, 0, 4, recent, None, 16, event=24)
```

In this engineering example the active cue predicts 35.2%, the hidden cue 20.6%, and a plain cue 16.1%. In each case `source_event` is 8. The separate `old` field is 1, null or 0. `event` is the zero-based target. `lag` counts bass attacks and must be in 8–64. Choose the cue from the **written** position before reading the old flag. On a repeated ground use the same position in an earlier statement. If hidden or unavailable, keep its identity, never replace it with another cue. A single slope is shared across lags. The runtime exposes training support for the supplied lag and never pretends to have fitted a distinct slope for it.

`quarters` and `beat` use written quarters. Pass the full signature when known. Numeric meter gives quarters per bar with quarter pulses. Use one to four immediately preceding flags in chronological order. Training used four, so shorter histories extrapolate. `recent` and `full` are the two estimates. `delta_logit` is the old flag minus its score-only probability, multiplied by 1.04336. `old=None` sets that offset to zero. `enabled` is false. A separate intervention can compare this offset on an eligible opportunity while preserving the source seed, constraints, omissions, budget and prefix. This study measures conditional probabilities. It provides no evidence of a changed played key, preferred playback or historical correctness.

## Performed evidence

The R025 extractor verifies the [ACoRD source](../../../player/SOURCES.md), alignment, MR05 intervals, and the actual bass anchor indices and times for 175 takes across five works. The single-track MIDI does not label anatomical hands. Use the pitch and time screen after excluding aligned bass attacks. For each eligible target, choose the nearest written bass match 8–64 attacks back with equal key, span, meter, downbeat and denominator-pulse flags. Ignore multi-figure positions. Keep a row only if the chosen cue, target and four recent single-figure intervals are observed. A match is a recurring **position type**. No held pair had the same complete three-event bass, duration and figure context on both sides. Literal keyboard variations are checked separately.

| Partition | Comparisons | Distinct score pairs | Players | Recent loss | With cue | Recent Brier | With cue |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Works 1–3, fit | 2,688 | 95 | 7 | .3437 | .3251 | .1033 | .0974 |
| Work 4, development | 375 | 15 | 6 | .6113 | .5374 | .2005 | .1772 |
| Work 5, test | 824 | 30 | 7 | .5201 | .4430 | .1694 | .1419 |

Loss is binary natural-log loss. Each work has equal total weight, then each player within a work. The ridge-logistic baseline uses clipped log duration, downbeat and pulse, latest flag and means of the last two and four flags. A score-only fit centers the old flag. With baseline logits fixed, a second fit estimates the one old coefficient. Training weight totals 100 per work, ridge 2 with 0.1 for the intercept, up to 40 Newton iterations. That penalty scale is an engineering choice. No thresholds were chosen on the evaluation works. The grouped shuffled-label refit uses seed 250408. Earlier versions of ContinuoNet have seen this repertoire. Tied observations and repeated takes are dependent.

**Calibration remains imperfect.** On work 4, five equal-width bins give absolute calibration error .1702 → .1347, with mean predicted .1358 against observed .2705. Work 5 improves .1100 → .0750, with mean predicted .1707 against .2456. Shuffled-target loss was .5896 and .4952 respectively. The full model beats the shuffled fit on both held works, while the recent model alone loses to it. Treat absolute probabilities with care.

### Which distances are supported?

| Distance | Train comparisons / pairs / works | Development | Test |
| --- | --- | --- | --- |
| 8 attacks | 168 / 6 / 3 | 0 | 0 |
| 16 attacks | 131 / 5 / 2 | 0 | 62 / 2 / 1 |
| 8–15 | 1,251 / 44 / 3 | 72 / 3 / 1 | 273 / 10 / 1 |
| 16–64 | 1,437 / 51 / 3 | 303 / 12 / 1 | 551 / 20 / 1 |

All observed distances are enumerated under `lags` per partition. The 16-attack test loss improves .8211 → .6426 but is based on only two written pairs. There is no held estimate at exactly eight attacks. With matched phase **and** written figures, gain was .1154 across five development pairs and .0407 across four test pairs. At 16 or more attacks, gain was .0727 and .0883.

### What else could explain it?

- An unrelated old position in the same performance, chosen by similar duration and metric class then distance, loses to the actual cue by .0025 and .0123 on works 4 and 5. Using a neighboring take of the same player at the corresponding position **wins** by .0185 on work 4 and loses by .0084 on work 5. The latter comparison had 822 eligible rows. The neighboring take is an offline negative control.
- Five of six players benefit on development. With each performer excluded from fitting and evaluated separately on held works, six of seven improve. Player 8352 reverses by .0043. Removing one training work at a time retains a pooled gain of .0626–.0674.
- An additional recent model that already sees the smoothed activity rate earlier than the last four events, excluding the chosen cue, gains .0590 and .0632 from the old flag. In a **post-fit** stress test a competing mixture weights the two old-flag outcomes by that rate at the frozen coefficients. It improves development loss to .5309, but loses on test at .4665. Deleting any single held player or position still leaves a gain over recent alone.

## Written transfer

The separate [R011 keyboard staff partitions](../../../player/BAR-SPLITS.json) retain variations and aligned refrains, without wind, vocal, canonic or local-only examples. Use normalized upper-staff attack positions inside the central 20–80% of each written beat. There is no invented bass pitch threshold or millisecond clock. Omit flagged duplicate targets and the first four beats of each statement so the recent window cannot cross removed intervening material. A lag here counts **aligned beats**. It is neither an actual performed interval nor a number of bass attacks.

The independent written fit used 948 training beats from Pachelbel, Frescobaldi and Bach. Its old slope was 1.2905. Recent and full loss on 384 development beats were .3042 and .2905. On 232 test beats they were .4430 and .4254. Applying the performed slope to the written baseline and centering improved HWV 310, HWV 430d and BuxWV 159, and reversed on HWV 432 (−.0365 gain) and BuxWV 161 (−.0042). The entire frozen performed model underestimates written activity, predicting .5181 on test against .8219 observed. The [measurement file](measurements.json) retains these distinct transfer arms and the half-statement wrong-position control. No written score supplies the portable coefficients.

## Reproduce locally

The [source ledger](../../../player/BAR-CREDITS.json), [score notes](../../../player/studies/repeats/README.md) and [credits](../../../player/SOURCES.md) retain authors, editions and licenses. The ACoRD-derived measurements and distribution follow [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). The adaptations here are attack-window classification, pairing, regression and diagnostic transfers. No individual performance or source score is redistributed. All required input paths and hashes are pinned in [observations.py](observations.py). From this checkout with the authorized local archives present, run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -B pretrain/round025/returns/fit.py
.venv/bin/python -B pretrain/round025/returns/check.py
```

The fit compares every row to the portable implementation. Checks re-extract the observations, verify disjoint works and actual cue identities, hide or alter earlier flags, and run only the module and its JSON in an isolated temporary directory. Individual rows stay under ignored `local/round025/returns/`.

## One return in the guarded player

[Optional gate](echo25.py) · [Paired panel](echo_panel.py) · [Contrasts and failures](echo_results.json) · [Adversarial tests](check_echo.py) · [Strict control results](echo_checks.json)

**Leave this experiment off by default.** One example with a clear change survived the full control. In a three-pass ground at 68 quarter notes per minute, showing the gesture played eight attacks earlier changed the right hand from one attack to seven. Both readings preserved the bass, all earlier attacks and releases, earlier fingers, full left hand including fingers, the entire tempo map, all structural grips and registration. These are verified changes to played keys. There is no listening judgment or established stylistic preference.

The following is the explicit R025 configuration. The panel tested the hook in memory on the pinned R024 parent. Its integration into a separate archive should be checked against these same MIDI digests.

```python
cfg = dict(text='C3 D3 E3 F3 | E3 D3 C3 D3', key='C', meter='2/2', bpm=68,
           passes=3, finish='C3*4', instrument='harpsichord', school='continuo', seed=25133)
hidden = reader.chains(**cfg, repeat=dict(event=11, lag=8, hide=True))
visible = reader.chains(**cfg, repeat=dict(event=11, lag=8))
```

### What the player can know

`echo25.policy(repeat)` accepts `None` for off, `dict(trace=True)` for a passive audit of both distances, or a single target as above. The hidden control removes only the old flag from this model. It preserves all existing channels of the player's memory. Events count bass attacks from zero. The hook uses `z=echo25.adjust(self,i,head,z)` immediately before priority placement in `voice20.Player.decide14`. It does not draw a new random number.

- Require a whole number of actual passes between cue and target. Match local slot, written pitch, spelling, figure, duration, phase and key signature. Exclude the appended finish, multiple figures on the target, cue or any of the last four bass attacks, and targets outside the observed training lengths of ½, 1 and 2 quarters. The model pools lengths and delays. In training, 8-attack pairs had ½ or 2 quarters, and 16-attack pairs had ½ or 1. The 1-quarter example at lag 8 interpolates across lengths using that shared coefficient.
- Require a free entry with both the plain and ornament choices present. Exclude incoming obligations, handoffs, held keys, omissions, forced choices, nearby cadences, hemiolas and the marked sixth passages. At the last three written slots, abstain even when the ending is unclassified. The inherited player can still withdraw an ornament or choose a legally bound exit later.
- Read the earlier bass and all fresh right-hand strikes from committed keyboard contacts, in integer ticks and the exact performed time numerator. Close the newest observation at the current bass attack. The old and four recent flags, contact evidence, source identity, model probabilities and logit offsets are recorded separately. There is no current or future ornament, release, clock forecast or eventual attack count in the predictor.
- Add half the model's log-odds residual to ornament and subtract half from plain. The free logit stays fixed, though its probability can move under normalization. The opening, priority, existing learned biases, gesture realization and full solver continue as usual. Movement in a bass span and the ornament gate are different targets. This transfer tests the effect of a fitted residual without treating an activity probability as a calibrated ornament probability.
- `echo25.verify(p,repeat)` independently decodes emitted MIDI using the performed tempo map. Reject a changed earlier strike, interval, recent flag, cue, written correspondence or offset. Read back the final target flag independently. The gate can choose an ornament and MR04 may still select a plain key. Preserve both the gate decision and the later entry label.

For an active test, obtain an unmodified or hidden reference. Hold `echo25.matched(base)` under the reader lock during the candidate solve. It restores the native player even on interruption. After verifying that solve, `echo25.compare(base,p,repeat)` requires the complete tempo map, allocation and written content, registration, cadence plan, grips through target, earlier contacts including complete releases, earlier finger assignments and entire left hand to match. A changed reading needs a real right-hand attack change in the target span. Later grips can respond and their agreement is reported separately. If the checks fail, retain the reference and disclose the decline. Use the player’s normal evidence seal after attaching diagnostics.

### Fixed panel

Both C-major grounds use three 8-attack passes and a final C. One moves by step in quarters at 68 BPM. The other moves in half notes at 78 BPM. All 64 source requests completed. Passive tracing preserved MIDI and fingering on all 64. At each eligible gate, the panel bounded the effect of the fixed draw using the original probabilities with an allowance of 0.000006 for five-place rounding. Every possible crossing and one stable case per ground were replayed with both cue conditions. These counts describe the specific final source gates screened. They are not an exhaustive replay of speculative attempts withdrawn during earlier retries.

| Ground | Lag | Eligible | Changed MIDI | Strict passes with change | Strict activity switches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steps | 8 | 163 | 10 | 7 | 1 |
| Steps | 16 | 61 | 2 | 1 | 0 |
| Half notes | 8 | 12 | 0 | 0 | 0 |
| Half notes | 16 | 3 | 0 | 0 | 0 |

All 12 crossings had an active cue. Across 239 opportunities, 59 cues were plain. All changed cases had later tempo divergence during ordinary feedback, so the controls repeated them using the exact reference tempo map. Four candidates still failed. Seed 25132 event 8 changed fingers and left hand. Seed 25151 event 16 at both distances also changed earlier contacts after solver retries. Seed 25152 event 8 changed the left hand. The two stable controls were byte-identical. Seven of the eight passing changes preserved every grip, with only seed 25151 event 15 adapting a later grip.

- At seed **25133**, event 11, lag 8, the actual cue came from event 3. The recent flags were 1, 0, 1, 0. Hidden, one right-hand strike sounded 56 ms into the bass span. Visible, strikes sounded at approximately 16, 138, 229, 334, 421, 612 and 736 ms. Both full solves passed. This was the only accepted change of the central activity flag.
- At seed **25152**, event 21, lag 16, the cue came from event 5. Three upper attacks within the first 19 ms became four by 130 ms, below the central-activity threshold. The 8-attack cue also happened to be active. Both distances lead to the same result here, so this contrast cannot distinguish their effects.

In a separate set of controls, eleven malformed instructions and eight forms of tampering were rejected. Interrupting a policy or the fixed clock restored the previous context. Nine unavailable opportunities, including light, written omission, all ornaments off, a split figure, unsupported length, wrong cycle, one-pass duplicate text, finish and closing slots, preserved the reference MIDI and fingers exactly. Changing a later attack left the earlier evidence intact while invalidating the complete player seal.

Reproduce the panel and strict replay in a fresh process from the repository root, after setting the single-thread variables above. The R024 zip and unpacked files are checked against their hashes. No on-disk player is modified.

```sh
.venv/bin/python -B pretrain/round025/returns/echo_panel.py
.venv/bin/python -B pretrain/round025/returns/check_echo.py
```
