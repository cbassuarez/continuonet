# Where to leave room for movement

**Keep this distribution experimental.** A learned preference for longer notes and positions on a pulse improved seeded placement on both ACoRD evaluation works. The same written budget produced somewhat fewer right-hand contacts in two short exercises. In one case the bass came off almost 0.8 seconds earlier. Listen to that release before considering a change of default.

[Plan frozen before fitting](PLAN.md) · [Measured losses and gates](study.json) · [Written transfer](transfer.json) · [Two phrases fixed before playback](AUDITION.md) · [Emitted MIDI comparisons](playback.json)

## What is learned

The player offers a position for ornamentation or withholds it. The player still has to find a free voice, respect its school and discharge any prepared resolution. This component learns a shared ordering of opportunities. No school or instrument labels were inferred from musicians, movements, figures or timing. The amount remains a user choice. A fixed opportunity count can lead to different numbers of sounding notes.

`practice23.predict(slots, meter, bpm)` takes the expanded sequence of written slot dictionaries with quarter-note times, durations and within-bar beats. Use an explicit time signature to retain denominator pulses. A numeric meter describes the bar in quarters with quarter pulses. The common tempo cancels for log-duration comparisons. Features never see performed keys or timing. The portable module and [weights](practice23.json) need only the Python standard library.

For the selected joint model the score is 0.74301 times log₂ of written quarters clipped to ±3, plus 0.37100 on denominator pulses, minus 0.00464 on downbeats. The small downbeat coefficient carries no general rule against bar starts. Expanded changes of figure use their own time slots. Training excluded multi-harmony bass spans because the measured movement cannot be localized securely within them. Split figures, repetitions and final notes are extrapolations. Full-bar sequences of identical durations and phases give identical scores.

The host first counts the survivors of its existing seed draw among eligible positions. It keeps exactly that many in descending order of score minus logit of the same draw. A constant vector reproduces the same mask. Light positions recur through repeats, explicitly omitted indices stay fixed, and changing only the amount preserves nesting. No extra random sample is taken. Use `distribution='ranked'` for this comparison and `distribution='lottery'` for the control.

## Performed movement

The [MR05 extractor](../../microrhythm/placement_performance.py) links MIDI attacks and releases to verified bass intervals. Its mobile screen includes short approaches, returns and shakes and can capture ordinary voice leading. Its stricter compact screen requires more specific timing evidence. The 175 takes contain 16,122 matched spans. Removing 1,370 with figure changes leaves 14,752 observations at 457 distinct written positions, 129 mobile and 60 compact detections. A negative means no matching event was detected. Seven players performed each work five times.

Fit once on 001–003 using same-take positive and negative pairs. The 71 training positives occupy 50 distinct score positions. Work 004 contributes 17 positives at 14 positions in 10 informative takes. Work 005 contributes 41 at 27 in 14 takes. One musician accounts for 20 of those 41. The works were already studied in earlier rounds. The [fit](fit.py) keeps all takes in the audit and weights contributing works, musicians within work and takes within musician equally. Cross-entropy is in nats per positive-negative pair. Lower is better. Recall averages over the same 256 seeds at each of three amounts.

| Input | Train loss | 004 loss | 005 loss | 004 recall | 005 recall |
|---|---:|---:|---:|---:|---:|
| Existing lottery | .693 | .693 | .693 | 49.8% | 50.4% |
| Written time | .583 | .561 | .633 | 57.9% | 54.2% |
| Metrical phase | .660 | .610 | .646 | 53.4% | 52.7% |
| **Time and phase** | **.568** | **.531** | **.619** | **60.2%** | **55.3%** |
| Add figure and following bass motion | .553 | .524 | .624 | 60.7% | 55.0% |
| Full model with shuffled training labels | .679 | .696 | .676 | 49.7% | 51.2% |

The richer model improves the fit but loses its advantage on 005. It fails the fixed gate. The selected joint model also has limitations. On 005, raw pair concordance is .606, below time alone (.625) and phase alone (.640). The loss and seeded recall reward how strongly the model favors a position, while concordance counts only the order. One shuffle provides a control, with no significance claim. The exact selected counts per take, seed and amount are regenerated in `local/round023/practice/kept.json`.

| Additional check | 004 joint loss | 005 joint loss |
|---|---:|---:|
| Compact detections | .521 | .649 |
| Only spans with an observed upper host | .601 | .673 |
| Manual alignments | .592 | .684 |
| Train without each evaluated musician | .543 | .637 |

The player-disjoint comparison beats the constant for four of five contributing players in 004 and three of four in 005. Withholding a musician from the three training works removes all their takes. On 005 the weakest player has loss .694, and time alone gets .635 across players in this check. Host filtering and manual alignments also narrow the advantage. Only four and eight positive spans remain in the two manual subsets. The component has little evidence for a new repertoire or meter.

## Written signs as a separate transfer check

[Transfer code](transfer.py) joins the earlier DCML upper-attack rows to the minimum sounding pitch of the lowest written staff. At a fresh bass attack, group simultaneous upper voices once and ask whether any bears a short trill, mordent, turn or grace. Ignore the ambiguous other class and overlong bar positions. A duration runs to the next fresh lowest attack, changed bottom pitch, silence or repeat-segment boundary. Repeats stay folded. The inherited eighth-prelude exclusion is preserved. These written signs do not label an improvised response. No score rows contributed to the fit.

| Collection group | Positive / eligible | Movements beating constant / ranked | Joint loss | Phase loss |
|---|---:|---:|---:|---:|
| Concerts 1–10 | 2,302 / 7,698 | 49 / 65 | .649 | .640 |
| Concerts 11–12 | 428 / 1,552 | 9 / 11 | .609 | .629 |
| Concerts 13–14 and Parnasse | 466 / 1,817 | 12 / 15 | .638 | .634 |
| Keyboard | 59 / 413 | 5 / 7 | .550 | .617 |

Weight collections and contributing movements equally within each inherited split. One of eight keyboard movements has no informative pair. The final concert grouping favors phase alone slightly. The score evidence supports caution about transfer.

## What changed at the keys

The [check](check.py) loads the verified R023 archive `ff3841f93e60` in an isolated process. A second process loads only the two inference files with site packages disabled. Logits match. In 5,376 comparisons over three prompts, seven amounts and 256 seeds, both distributions preserve the expected opportunity counts, mandatory omissions, off and full endpoints, and nesting. The uniform 3/2 control keeps the exact seed mask.

The [two specified prompts](AUDITION.md) use the first seeds where the masks differ. This deliberately tests consequences of changed masks and cannot estimate how often a difference occurs. Across four schools and two instruments, all 32 readings passed the keyboard, figure, fingering and cadence checks. Omitted slots carried placement, resolution and spread actions. No added grace or diminution tags occurred there. No additional left-hand notes were played, so this test supplies no evidence on left-hand ornament training.

* On the C-major phrase, seed 23001 moves one opportunity from F2 to the closing C3. Both arms keep six of eight positions. For continuo on harpsichord the first removed right-hand attack is MIDI 67 at tick 7835. A new contact arrives on MIDI 64 at 11594, near the closing bass at 11520. The right hand makes 38 attacks in either arm.
* On the repeated A-minor prompt, seed 23002 keeps seven of 17 positions. Light F3 slots 5 and 13 remain omitted. The ranked arm opens both A2 positions to movement. On harpsichord with continuo practice the first light F3 at tick 10080 changes its bass release from 11297 to 10399. The returned trajectory records gesture 20 with gate .845219 in the control and 14 with gate .221468 in the ranked reading. Applied to 1440 ticks these yield 1217 and 319 ticks of sounding bass. The earlier release measures 797.154 ms on the two emitted tempo maps. An earlier change of upper notes can affect later gesture selection through performed history.

All 16 pairs change right-hand attacks. Twelve reduce the count, two preserve it and two increase it. Totals go from 727 to 713. Bass pitch and onset tick and the registration stay fixed. All tempo maps change. Maximum bass onset differences are 11.032 ms in C and 110.814 ms in A minor. Each of the eight A-minor pairs changes at least one bass release tick. The test checks emitted MIDI. Listening and physical keyboard review remain open.

## Reproduce

From the repository root with the existing local archives and R023 package available, run

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -B pretrain/round023/practice/fit.py
.venv/bin/python -B pretrain/round023/practice/transfer.py
.venv/bin/python -B pretrain/round023/practice/check.py local/round023/player-50e43788b5e3
```

Inputs are checked against pinned hashes. Per-musician and per-movement diagnostics remain local under `local/round023/practice`. The packaged reader owns the allocation and the player owns final projection. This directory contains no changes to either.

## Credits and terms

The performance fit adapts [ACoRD](https://hdl.handle.net/11234/1-5963), Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), through the project's alignment and movement screens. See the [source credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 license](../../../player/ACoRD-LICENSE.txt). The derived coefficients retain attribution, noncommercial and share-alike terms.

The written comparison adapts the DCMLab Couperin [keyboard studies](https://doi.org/10.5281/zenodo.14984598) and [concert collections](https://doi.org/10.5281/zenodo.15027239) by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. The source READMEs specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and the citation metadata lists CC BY-NC 4.0. Preserve both notices and the share-alike terms. This check uses derived counts and rankings.
