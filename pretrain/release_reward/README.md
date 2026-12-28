# R165 reinforcement ablation

The learned adjustment changed what played in 49 of 72 matched requests. **This comparison found no reliable gain on the training objective.** No listening preference was collected.

| Measurement | Installed residuals | Zero residuals |
| --- | ---: | ---: |
| Successful requests | 72 of 72 | 72 of 72 |
| Verified key presses | 7,966 | 7,888 |
| Observed bass events | 1,328 | 1,328 |
| Mean original reward on final performances | 0.398550 | 0.399631 |
| Form | 0.468044 | 0.470957 |
| Gesture frequency affinity | 0.515428 | 0.519594 |
| Gesture pair affinity | 0.140958 | 0.141936 |
| Pace | 0.459876 | 0.458725 |
| Mean effective gesture categories per performance | 6.270 | 6.367 |
| Pooled effective gesture categories | 11.626 | 11.667 |

The mean paired reward difference was −0.001081, with a 95% bootstrap interval of −0.004349 to +0.002501. The installed adjustment scored higher on 29 requests, lower on 20 and tied on 23. Five of the 12 families gained on average and seven lost. Both effective diversity ratios cleared the original 95% floor, at 98.48% per performance and 99.65% pooled. The original criterion also requires an increase in mean reward. This evaluation did not meet that criterion. It supports neither a preference claim nor a decision to replace the installed settings.

## What changed

All three arms ran the sealed R165 reader with identical score, requested seed, settings and internal search rules. The unmodified reader is the reference. An intervention returning fresh copies of the same four arrays reproduced all 72 performances, including their evidence digests. A second intervention replaced only play.selected() with four zero arrays of the same dimensions. The underlying models, previous performance feedback, other learned updates and physical constraints remained active. The installed phrase, strand, gesture and touch arrays match half of models/full.npz exactly. This isolates one reinforcement adjustment within R165. It does not measure the contribution of every learning stage.

Every successful output passed reader.verified24. Each decoded MIDI attack and release, pitch and track matched both the executed actions and the fingering ledger. The 49 changed MIDI files had different key schedules. Pitch counts by track differed on 26 requests, attack tick multisets by track on 46, release tick multisets by track on 48 and tempo maps on 47. Written bass schedules and registration were unchanged. The other 23 files were byte-identical. In four of those 23 the logged head choices changed anyway. One changed reading, seed 637242, retained the same four logged choices throughout, with a release differing by 12 ticks at the first changed key. Comparing only head choices would miss both effects.

## Reward and evidence

The original reinforce.reward uses 18% variation form, 19% observed gesture frequency affinity, 23% gesture-pair affinity at lags 1, 2 and 4, and 40% attack-rate pace. Its references come from the sealed model. It is a statistical objective. Neither musical quality nor listener preference is directly measured.

The excluded adapter check reproduced the original function's value exactly from a native training-format keyboard and observed category sequence. That internal rehearsal had 54 key presses. The final R165 reading had 56. We therefore applied the original reward function to the executed notes and reclassified each final right-hand window with the player's history.observe, including held contacts. No rejected rehearsal supplied a reward to the panel. In each arm one of 1,328 final labels differed from the logged category, both at the eleventh bass event of seed 637276. Substituting the logged labels gave 0.398595 versus 0.399683, the same direction.

The 12 original exercises have distinct whole relative pitch and duration profiles. None matches the 10 training examples, three development examples in reinforce.py or the adapter pilot under that check. This does not exclude shared short conventional patterns or overlaps elsewhere in training. Each exercise has six variants with two to four repetitions, both keyboard instruments, varied tempos, practices and ornament levels. Each variant uses a different seed across the bank and the same seed across arms. Each exercise uses all six arm orders exactly once. Random generators were reset per arm, preserving the reader's seeded draws. New histories and fallback decisions were allowed to propagate. No failures were dropped. The primary estimate averages paired differences within each exercise and then across the 12 exercises. The percentile interval resamples those 12 exercises with replacement 20,000 times. This small synthetic bank describes a specific checkpoint and range of requests.

## Reproduction

Use Python 3.14 with NumPy 2.4.2. Pass an extracted local R165 research player with checkpoint 87834deebbb4c594e68d986945915528cfd8982c3e327090bcd638accd15e560. The script checks every manifest member and reads the local reward dependencies. Rebuilt releases with changed source manifests require their own evaluation.

~~~sh
python -B lineage.py "$PLAYER"
python -B probe.py "$PLAYER"
python -B ablate.py "$PLAYER" --out repeat.json
python -B report.py --input repeat.json --out repeat-summary.json
python -B inspect_cases.py "$PLAYER"
~~~

Run python -B report.py to regenerate summary.json using the supplied observations.json without the player. bank.py contains the complete fixed exercises and requests. PLAN.md describes the decision before running them. The source archive, model weights and third-party training data are excluded from this study folder.
