# What does a still bass make possible?

## Decision before fitting

> I want to hear a player think across the five long Ds in my old air. Give the right hand a reason to go somewhere while the bass stays there. Let a finger wait for a neighbouring part to answer it. I want a different route on another take, a real arrival, and space for a soloist. Keep every written bass attack and figure. Show what survives in the sounded hand on a held bass, repeated chords, a different key and a passage where you should leave well alone.

Train one small pedal model, separately from general long-note activity. The question is which interval family comes next **given a change** above one unchanged lowest note. Pretrain on runs of at least four continuous written quarters from Couperin Concerts 5–10, W. F. Bach training movements and Scarlatti K1–30. Reserve the clavecin preludes. No repeats unfolded, no ties counted twice. Reduce sounding sets at upper entries to relative intervals and collapse consecutive equal families. Count moves within each run only. Adapt once to the two local historical teaching prints, separating the two basses in Heinichen and omitting Corrette's framing events. Include an unconditional rival, a shuffled-destination fit and the pretraining fit alone. Compare mean negative log probability by title on the previously studied Concerts 11–14 and Parnasse. Leave Concerts 1–4 unseen. A small diagnostic sample can establish neither a historical rate nor an Italian performing norm.

Use the learned transitions only if they beat unconditional prediction on average in diagnostic music. Keep adaptation offline if it harms that average. Check a tiny count and the serialized model. Compare the fit against the same search with no transition evidence. The caller supplies available divisions from meter and elapsed time, a harmonic vocabulary, literal obligations, a bound on repeated cells and a home arrival. These are editorial decisions. Do not learn a rate of embellishment from the teaching examples. The reader remains responsible for grips, resolutions, free divisions, key transfers, timing and MIDI. Reject a failed suggestion at the same seed.

Use the reported unfigured reduction with character 71102 and playing seed 71111 for browser playback, kept even if it fails. Reference is the same R115 practice mount with the old release policy only. Check that actual movement increases within the pedal without repeated full chords. Inspect eight fixed seeds on both keyboards, a single sustained bass, interior and reiterated explicit figures, continuation, an already changing pedal and a short negative. A test is a mechanical observation, without a vote for the result.

Before counting transitions, the cross-study inventory narrowed the additional keyboard scores to the 14 Scarlatti titles common to the earlier training splits. W. F. Bach is reserved for transfer in another experiment.

## What survived

[Training code](fit_pedals.py) and [per-title results](pedal_report.json) use the splits in [the Couperin reader](pedal_data.py) and [the Scarlatti reader](pedal_extra.py). The 41 passages include 19 held basses and 22 rearticulated ones. Sixteen supply 102 changes of interval family. Others stay in the inventory, including passages without any interior entries. The longest lasts 13 written quarters. The five-D example lasts 20, so using the fit across that whole example is an extrapolation.

The family is a coarse description of an upper pitch set relative to the stationary bass. Fifth, octave and third arrangements share a class. Other classes approximate a sixth, six-four, fourth, seventh, ninth or six-five. A missing upper part supplies no class. The reduction can treat a passing note like a harmonic change or miss a change under a held note. These labels cannot recover a lost solo melody. Score only the destination of each observed change. Both predictors exclude the current family, and each conditional row shrinks toward six observations drawn from the overall destination frequencies. The shuffled rival preserves source and destination totals, exchanging destinations only where both would remain changes.

| Fit | Mean loss by title | Concert 11 | Concert 12 | Parnasse |
| --- | ---: | ---: | ---: | ---: |
| Training frequencies | 1.535 | 1.301 | 1.412 | 1.892 |
| Shuffled training destinations | 1.557 | 1.181 | 1.392 | 2.097 |
| Previous family | 1.308 | 0.908 | 0.890 | 2.124 |
| Frequencies with teaching examples | 1.570 | 1.323 | 1.430 | 1.958 |
| Previous family with teaching examples | 1.361 | 0.885 | 0.950 | 2.247 |
| Shuffled destinations with teaching examples | 1.682 | 1.499 | 1.314 | 2.233 |

Smaller is better. The 37 diagnostic episodes contain 97 transitions across 20 episodes in just three movements. These works were used in model selection. Only the [first conditional fit](pedal_prior.json) enters the local player. Its loss is worse than the frequency baseline on Parnasse. The [two teaching prints](../../dev/practice/PEDAL_SOURCES.md) add 50 transitions but the average result deteriorates. Their adaptation stays offline. The [separate entry-timing experiment](pedal_pulse.md) stays offline too. Its extrapolation to nearly 17 active quarters over the 20-quarter test is unsupported.

## Performance test

The [planner](pedal_improv.py) recognizes a sustained bass or repeated attacks, including an interior passage. The same written pitch and figure must last at least eight quarters and six seconds. Candidates are unfigured tonic pedals, major dominants leading to tonic, or repeated plain 5/3, 6 or 6/3 on those basses. Existing changes, alterations, bare bass, explicit silence, sectional forms, marked lightness and the viol bypass the learned proposal. It has no knowledge of a missing singer. For use with a particular solo, write the intended changes.

The editorial grid leaves room for free divisions in long outer events and splits interior events evenly. It can admit shorter subdivisions in reiterated explicit figures. A constrained path uses learned weights at each branch, discounts immediate reuse of the same answer, reserves the return, and checks future feasibility. A major dominant leading home can reserve a six-four and fourth resolving to third. The home figure recurs inside every explicit 5/3 or 6/3. A written sixth stays present. The original bass, literal coverage, guide tones, physical constraints and continuity are checked in the reader or independently against its emitted events. The inlet register restriction yields to an incoming hand. Memory keys describe the written bass and figures, and historical observations come from what was played.

[Native checks](../../dev/practice/pedal_prior_test.py) and [matched schedules](pedal_played.json) compare 8 fixed seeds on two keyboards. The untrained comparison uses the same grid, guards and sampler with equal destination weights. The fitted weights changed the resulting MIDI on 12 of 16 trials against that comparison. No seed was rerolled. One or zero simultaneous three-key attacks occurred in each trained opening. Simultaneous attacks use exact rendered onsets to four decimal places, so a spread grip can count as separate entries.

| Instrument | Median onset groups before | Equal weights | Learned | Longest gap before | Longest gap learned |
| --- | ---: | ---: | ---: | ---: | ---: |
| Harpsichord | 10 | 17 | 17 | 12.69 s | 5.48 s |
| Organ | 9 | 15.5 | 14 | 21.39 s | 6.05 s |

The grid itself accounts for much of the greater movement. The fit changes which route is taken. Some previously busy takes become quieter. There is no preference result. The single long bass, interior tonic, dominant, paired pedals, triple meter, reiterated half notes, 5/3, 6 and 6/3 checks all passed. Four streamed readings remembered 0, 1, 2, 3 previous passes while the harmonic route varied. Eight protected cases matched the original result, including a long Italian closing third and an open fifth. Those two endings initially failed when the planner supplied a written third on the final note. They now remain with the cadence reader. The four-pass test uses a key-signature close. A terminal Italian inflection can still change the statement identity under the underlying reader.

## One pulse or two?

The first grid split both a bar of 3/4 and one of 6/8 into two equal parts. The [transfer panel](../../dev/practice/pedal_transfer.py) caught the loss of written pulse. The new grid offers three quarters in a slow 3/4 and two dotted quarters in a slow 6/8. An admissible division point can pass without an attack. The common-time default for structural changes is two quarters. This distinction belongs to the editor of the model. Only the relative weights for choosing the next family come from the fitted table.

At 58 quarters per minute and one fixed seed, [90 native readings](pedal_transfer.json) cover three keys, three time signatures, two keyboards and five inputs. The inputs are a single long bass and repeated plain, 5/3, 6 and 6/3 basses. All preserved their bass entries and literal targets and changed at least one upper pitch class in the planned grips. The 30 readings in 3/4 changed their MIDI, while all 60 in 4/4 and 6/8 kept their prior digests. These systematic combinations share material and a seed. They are mechanical tests, without independent musical ratings. The [mounted worker](../../dev/practice/pedal_meter.mjs) also reads the 15 C-major harpsichord cases through the actual schedule and take codec. The 20-quarter single note is a native stress case. Each of the browser examples fits the editor's 16-quarter limit.

## Reproduction and credits

Run from the shared checkout with the existing local score archives and sealed R115 available.

~~~
.venv/bin/python -IB pretrain/instrument_practice/pedal_data.py
.venv/bin/python -IB pretrain/instrument_practice/pedal_extra.py
.venv/bin/python -IB pretrain/instrument_practice/fit_pedals.py
.venv/bin/python -IB pretrain/instrument_practice/pedal_pulse.py
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/pedal_prior_test.py
CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/pedal_transfer.py
~~~

The local training study derives counts from the DCMLab encodings of [Couperin's Concerts](https://doi.org/10.5281/zenodo.15027239) and [Scarlatti sonatas](https://doi.org/10.5281/zenodo.14992884). See Hentschel, Rammos, Neuwirth and Rohrmeier, [Scientific Data 12, 685 (2025)](https://doi.org/10.1038/s41597-025-04976-z). Retain the archives' individual contributor notices and CC BY-NC-SA terms. This research use is local and separate from the public recording shortlist. No new performance recording or audio transcription enters this experiment.
