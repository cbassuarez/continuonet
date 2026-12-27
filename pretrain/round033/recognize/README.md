# Can you tell the dance from the keys?

## R033 first candidate bfdbf60bbf7b

The **primary 3/4 comparison failed**. Chaconne and passacaille produced different notes in one of 47 complete pairs, an organ example. The **secondary 6/8 comparison passed** the locked discrimination criteria on both instruments at both clocks. This test identifies the selected control in generated keyboard contacts. The evidence for the historical meaning of a title remains separate.

| Comparison | Clock | Changed / complete | Upper attacks alone | Contact ceiling | Held accuracy | Exact p |
|---|---|---:|---:|---:|---:|---:|
| Chaconne, passacaille | Fixed | 1 / 47 | 0 | 51.0% | 50.0% | 1 |
| Chaconne, passacaille | Ordinary | 1 / 47 | 0 | 51.0% | 50.0% | 1 |
| Sicilienne, gigue | Fixed | 32 / 48 | 20 | 83.3% | 81.25% | .03125 |
| Sicilienne, gigue | Ordinary | 32 / 48 | 0 | 83.3% | 81.25% | .03125 |

Both keyboards had the same held accuracy. For the secondary contrast, eight of the 256 whole-line permutations did at least as well. The result is conditional on this small panel. The two fastest moving bass designs, B-flat and G minor, yielded chance accuracy. Three-name recognition in 3/4 was 41.7% fixed and 43.1% ordinary. In 6/8 it was 54.9% and 52.8%. Off-meter names fall back to the earlier reader, so these three-way results can reflect recognition of the active option alone.

The [post-panel comparison](bfdbf60bbf7b-dance-change.json) shows why the distinction is measurable. At fixed tempo, the 48 siciliennes and 48 gigues yielded 3,247 and 3,250 upper strikes. Their dotted groups numbered 44 and 2, with 10 and 52 equal groups. R031 had 2 and 2 dotted groups. Dotted means three attack groups at pulse fractions 0, 1/2 and 2/3 on the rounded grid. Equal means 0, 1/3 and 2/3. In the first C case at seed 33071, on both keyboards, MIDI 60 starts at tick 720 versus 480, a difference of 187.5 ms. A later onset moves by two ticks. All keys, releases, left contacts and the tempo map match. Overall ten pairs on each instrument changed only upper attack times at fixed tempo. Every changed ordinary performance also had a different tempo map.

All 288 off-meter calls matched R031 exactly. Across supported names, changing the reader and enabling the study changed 295 of 380 successful schedules relative to R031. That overall change includes the shared treatment of the upper hand. Only comparisons **within** R033 isolate the supplied style. The 32 locked alias comparisons and 42 [additional spelling checks](bfdbf60bbf7b-dance-aliases.json) matched canonical MIDI. Each canonical reading differed from the unspecified comparison.

**Four refusals.** The [results](bfdbf60bbf7b-dance.json) retain both 3/4 titles at both clocks on the same G-major harpsichord line, seed 33083. All reached the MR09 committed-motion guard. A read-only traceback on chaconne showed that the sounded B4 in slot 4 ended at 14213 ticks fixed and 14234 ordinary. The cadence required 14400. Both logged pulse choices were compact. The declines remain excluded as whole matched sets. No rescue seed or adjusted classifier.

## R033 repair 646faf48671a

[All 720 requests succeeded](646faf48671a-dance.json). The [repair check](repair.json) verified exact agreement in schedule, tempo, score and MIDI digest for all 716 previously accepted results, including 668 canonical calls, 40 controls and eight repeats. The two manifests differ only in `voice15.py` and `r033/commit33.py`. The repair preserves a claimed cadence contact during release planning. The G-major exercise now takes a different legal route. B4 begins at tick 11520 with no committed ornament at slot 4, and the player makes no promise of a sustained turn through tick 14400.

This is a replay of an exposed panel. The first candidate above remains the original test. Chaconne and passacaille now differ in **one of 48** at each clock. Held accuracy stays at 50%. The 6/8 result, [42 spelling matches](646faf48671a-dance-aliases.json) and [288 exact off-meter matches](646faf48671a-dance-change.json) are unchanged. Three-name accuracy becomes 41.0% fixed and 43.8% ordinary in 3/4. The restored G-major entries also change which examples are available for training the descriptive three-name classifier.

### Timing on the eight body bars

Counts sum the 48 performances per label. A pulse counts at most once in either three-group column. Strikes count separate keys even on simultaneous attacks.

| Clock | R033 control | Dotted | Equal | Strikes |
|---|---|---:|---:|---:|
| Fixed | Sicilienne | 44 | 10 | 3,247 |
| Fixed | Gigue | 2 | 52 | 3,250 |
| Ordinary | Sicilienne | 46 | 10 | 3,191 |
| Ordinary | Gigue | 2 | 51 | 3,215 |

The distinction is clearest on long harmonies. In both clocks the held 6/8 pair accuracies by ground were 100% for C, D minor, G and E minor, 83.3% for A minor, 66.7% for F, and 50% for B-flat and G minor. These grounds differ in harmony as well as rhythm. No bass-duration threshold follows.

## Frozen R031

The R031 reader gave the same exact notes in **46 of 48** chaconne and passacaille pairs at a fixed tempo. Even an observer given the matched score and seed, who already knew the correct label for every distinct performance, could score at most **52.1%** by reading those contacts. The held classifier scored **50.0%**, chance for two names.

The [locked panel](panel.json) contains eight new four-bar grounds, each stated twice and closed separately. It crosses three seeds, both keyboards and both meters. All 672 canonical and 48 control requests succeeded. The full R031 replay produced identical observation and prediction files on two runs. No retries. [Plan](PLAN.md) · [R031 measurements](a3989ae6308c.json)

| Pair | Clock | Different schedules / 48 | Harpsichord / 24 | Organ / 24 | Contact ceiling | Held accuracy |
|---|---|---:|---:|---:|---:|---:|
| Chaconne, passacaille in 3/4 | Fixed | 2 | 2 | 0 | 52.1% | 50.0% |
| Chaconne, passacaille in 3/4 | Ordinary | 2 | 2 | 0 | 52.1% | 50.0% |
| Sicilienne, gigue in 6/8 | Fixed | 3 | 1 | 2 | 53.1% | 50.0% |
| Sicilienne, gigue in 6/8 | Ordinary | 0 | 0 | 0 | 50.0% | 50.0% |

The exact blocked permutation p was 1 for all four pair tests. Three-way chaconne, passacaille and sicilienne identification was 33.3% in each meter and clock. The contact ceilings were 34.7% except for ordinary 6/8, where all three labels coincided in every set. The third label can lack support in the chosen meter.

The two fixed 3/4 changes occurred on the return, both on harpsichord at seed 33107, in B-flat and G minor. Both also changed the left hand. In B-flat, right-hand F4 starting at tick 19272 ended at 20273 or 25877, and total upper attacks were 78 or 80. The two ordinary changes involved different tempo maps and one different ground. Only one of the three fixed 6/8 changes retained the entire left hand.

The first-line spellings in the locked panel matched both canonical and unspecified MIDI. That cannot distinguish an alias from a fallback. A separate [post-hoc probe](a3989ae6308c-aliases.json) took the first pair with different contacts per clock, keyboard and meter. On four informative canonical arms, uppercase spellings matched the intended title. Ciacona, ciaccona, chacone, giga and jig reproduced the unspecified reading. The selected examples do not establish how other spellings behave generally.

## What can enter a prediction

[Replay](run.py) verifies the sealed archive, player provenance, request identity apart from style, written geometry and meter, MIDI key and finger checks, and agreement between final actions and decoded MIDI. The fixed diagnostic applies the same clock inside `play.perform` before any placement. Every tempo event and trajectory period must agree. Ordinary calls let the player adapt the clock. Neither mode passes seconds or tempo to the classifier.

[Scoring](score.py) uses only right-hand attack and release tick pairs for the eight body bars. A quarter is 960 ticks. Round to a grid of 80 ticks. At fixed tempo this is 62.5 ms. Merge simultaneous attack groups for rhythm counts, retaining a separate key count. Measure beat, interior and halfway activity, exact equal and dotted groups, keys no longer than half a pulse, carries across pulses, a quarter pulse of silence before bar lines, and recurrence and change on return. The ending cannot add attacks or extend the last body interval. There is no pitch, clock, left hand, registration, file identity or gesture label in a vector.

Each prediction holds out every example sharing its seed **or** ground within the keyboard and meter. On this complete panel the classifier trains on 14 matched groups per fold. Standardize on training data alone. Compare one vector at a time with the class means. Split distance ties equally. The confusion matrices show mean votes, with true labels in rows. Average seeds within each line, then lines and keyboards equally. For binary tests refit under all 256 exchanges of whole-line labels with both instruments and all seeds moving together. One primary test, chaconne against passacaille in fixed 3/4, and one secondary comparison, sicilienne against gigue in fixed 6/8, were declared before rendering. The ordinary runs are transfer checks on the same lines.

[Unit checks](check.py) recover a planted timing difference at 100% and return chance when only bass, pitch, tempo, ending and metadata vary. Changing the held target's partner and all other observations sharing the held line or seed leaves that prediction unchanged. A scalar calculation independently checks all 32 label assignments on a five-line test. The same-vector sham returns chance on every real contrast. A pass would show that the reader responds consistently on these exercises. Assessing historical practice or recognizing a dance by ear would require separate evidence.

## Rerun

Use the project environment and the sealed zip beside its unpacked directory. Two single-threaded workers run by default. Set `--jobs 1` for serial use. Add `--score-only` to rescore matching saved observations. The full schedule and prediction ledgers stay in ignored `local/round033/recognize/`.

```sh
.venv/bin/python -IB pretrain/round033/recognize/check.py
.venv/bin/python -IB pretrain/round033/recognize/run.py local/round031/player-a3989ae6308c
.venv/bin/python -IB pretrain/round033/recognize/aliases.py local/round031/player-a3989ae6308c
```

For a candidate append `--dance` to both replay and alias commands. This adds the same `upper='dance'` to every request. Run `compare.py` with the candidate report stem to verify off-meter fallback against R031.

```sh
.venv/bin/python -IB pretrain/round033/recognize/run.py local/round033/player-bfdbf60bbf7b --dance
.venv/bin/python -IB pretrain/round033/recognize/compare.py bfdbf60bbf7b-dance
.venv/bin/python -IB pretrain/round033/recognize/aliases.py local/round033/player-bfdbf60bbf7b --dance
.venv/bin/python -IB pretrain/round033/recognize/run.py local/round033/player-646faf48671a --dance
.venv/bin/python -IB pretrain/round033/recognize/compare.py 646faf48671a-dance
.venv/bin/python -IB pretrain/round033/recognize/aliases.py local/round033/player-646faf48671a --dance
.venv/bin/python -IB pretrain/round033/recognize/repair.py
```
