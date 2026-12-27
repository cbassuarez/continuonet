# R029 · When the upper hand waits for the bass

**Keep the learned wait disabled.** A brief upper gap is often already present when the bass lands. In 344 test cases with less than 45 ms available at the bass, a later upper attack brought 187 gaps into the 45–250 ms range. This supports measuring the remaining time on each hand separately. Neither hand position nor a score boundary reliably predicts when to wait across both test works.

For movement planning, preserve the measured release lead and any held keys. Where travel demands more time, the existing explicit option can delay just the upper entry and then recheck travel and obligations. Keep [whole-stream travel](../../round028/stream/README.md) a separate engineering constraint. There is no evidence here for automatically inserting 45 ms of all-key silence at a return.

## Two clocks at a bass arrival

[R027](../../round027/travel/README.md) asked about upper silence 75 ms before the bass. The [new plan](PLAN.md) moves the decision to the bass attack, before simultaneous or later upper strikes. At that point the previous upper posture must have cleared. Call the time since its last release **lead**, and the time until the next fresh upper strike **wait**. Upper gap equals lead plus wait. Separately, the preceding all-key gap runs from the last release of *any* earlier key to the bass and is zero while another key remains down. These are key gates. Acoustic decay, pedal, player intent and perception are unobserved.

[ACoRD](https://hdl.handle.net/11234/1-5963) supplies 175 cembalo takes from seven players of five works. Thirty-five takes have manual bass links and the rest use the existing offline alignment. Given those links, the predictor sees only the score, current bass onset and prior key history. The high contacts remaining after linked bass notes are removed approximate the upper hand. No anatomical labels are available. The [inventory](inventory.json) counts exclusions in order. Held keys, anticipations, written breaks, ambiguous anchors and earlier releases outside the measurement window are excluded. Of 2,211 eligible arrivals, works 1–3 supply 1,302 for fitting. Works 4–5 are held out here and were studied in earlier rounds.

| Held work | Eligible | 20–60 ms waits | Upper gap 45–250 ms | Already ≥45 ms lead | Reached 45 ms after bass | Both upper gap in range and all-key gap ≥45 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 372 | 112 | 282 | 194 | 88 of 145 short leads | 60 |
| 5 | 537 | 123 | 385 | 286 | 99 of 199 short leads | 103 |

The first fresh upper contact is classified in milliseconds as [0,20), [20,40), [40,60), [60,120] or absent by 120. The last category does not imply an eventual strike. Raw counts above include only observed gaps for the gap columns. A short release lead necessarily bounds the preceding all-key gap below 45 ms.

## Held predictions

Each cell gives multiclass log loss in nats and Brier score, lower is better. The [fit](learn29.py) gives equal mass to players, then works, takes and observations. The fixed ridge penalty is 0.01 on standardized slopes, with features clipped to ±4 standard deviations. History adds four completed entry windows to current upper release and prior bass articulation. Grip uses the former posture and distance to a possible three-pitch stack from the score. Phrase uses fifth resolutions with a major third, the following change, exact three-event recurrence starts and terminal position.

| Predictors | Work 4 | Work 5 |
| --- | ---: | ---: |
| Pooled | 1.3295 / .6639 | 1.2177 / .6039 |
| Pace, meter and bass motion | 1.3739 / .6729 | 1.1943 / .6003 |
| Add articulation | 1.3493 / .6655 | 1.1880 / .5951 |
| Add history | 1.3898 / .6813 | 1.1841 / .5922 |
| History + grip | 1.3843 / .6846 | 1.1971 / .5995 |
| History + phrase | 1.3948 / .6835 | 1.1877 / .5959 |
| History + both | 1.3894 / .6862 | 1.1986 / .6029 |

Adding both improves fit loss from 1.1801 to 1.1330. Every extension worsens held Brier on both works. Holding out each player as well, grip beats history on loss for 3/7 and 2/7 players. Shuffling grip within takes worsens loss to 1.4222 and 1.2222. At the 31 and 79 score boundary proxies, grip changes loss from 1.6082 to 1.4882 and from 1.3705 to 1.4064. History predicts 25.3% and 27.8% brief waits against balanced observed rates of 28.7% and 22.8%. [Full results](results.json) include manual alignments, short leads, tempo strata, shuffles and each promotion check.

Tempo and return coverage limit transfer. The slowest training third begins around 711 ms per quarter. Work 4 has 369/372 eligible cases above that threshold and work 5 has 344/537. ACoRD lacks marked ground repeats. Only six held observations from two written sites meet the motif proxy. In an [additional sensitivity check](support.json), match one ordinary control per boundary without replacement within work and player, holding accent and duration fixed, pace within a factor of 1.25 and lead within 20 ms on the same side of 45 ms. Prefer the same take. Site-averaged brief waits at boundaries versus controls were 22.2% versus 13.9% in work 4 (16 pairs, six sites) and 23.6% versus 24.9% in work 5 (33 pairs, twelve sites).

## Genuine returns on piano

The [separate piano check](PIANO.md) reuses the ten backward jumps in seven licensed takes mapped in [R024](../../round024/closing/README.md). No return had a 45–250 ms preceding all-key gap at either attack tolerance. Eight exceeded 250 ms at the main tolerance. Nine of ten gaps exceeded the mean at the preceding two downbeats. Against continuations following the *same three written bars*, just 4/9 were longer, falling to 2/9 with tighter onset tolerance.

An additional score check found at least a pulse of preceding key rest already in eight nominal score MIDI returns, measuring attacks within ±2 ms against the median of three preceding pulse lengths. The [source report](piano.json) counts 338 zero-duration score notes ignored by the reader across seven score reads, including repeated scores. Performance reads reported no issues. These piano sites cannot establish a continuo wait between uninterrupted phrases.

## Player check

[Verified R028 MIDI](emitted.json) from 136 ordinary project exercise calls gave 192 cycle returns and 40 marked boundaries. Of 232 joins, 110 held upper keys, including 51 with inner holds. On all 122 eligible joins the measured upper gap agreed with the player's physical ledger within 0.01 ms. The ledger counted 32 upper breaths across 232 joins. Just 12 joins had ≥45 ms of preceding all-key clearance.

The history model expects 19.01 brief waits among 63 eligible harpsichord joins versus six emitted. On organ, an unsupported instrument for this human fit, it expects 19.16 among 59 versus eight emitted. This discrepancy describes the exercise panel. It gives no target rate for the player.

Five previously selected explicit organ waits reproduced both original and changed MIDI digests, with identical left hand, tempo, registration, release lead and preceding all-key gap. All five ended at 55.07–55.67 ms of upper clearance. For example, in `late_bass` the old upper hand released 20.049 ms early. The later entry waited 35.442 ms after the bass. The travel margin rose from 9.36 to 44.80 ms while the preceding all-key gap stayed at 20.049 ms. This demonstrates the mechanical distinction only. No audio or listener judgment was collected.

## Reproduction

Run from the repository root with the existing licensed inputs and pinned R028 archive. Extraction writes private numerical rows to `local/round029/breath/`. The panel checks the ZIP, manifest and files before loading the reader.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for step in extract29 learn29 support29 piano29 emitted29 test29
do
  .venv/bin/python -IB "pretrain/round029/breath/$step.py" || exit 1
done
```

[entry29.py](entry29.py) and [weights.json](weights.json) supply a diagnostic Python export. `estimate(plan, i, anchors, contacts, model='history')` accepts the score fields in `extract29.score`, zero-based event, bass onset/release pairs or missing links, and non-bass pitch/onset/release triples in integer microseconds. A held key can end at cut + 1. It returns a refusal reason or five probabilities with `enabled=False`. Tests erase future contacts and censor ongoing gates, refit the stored weights, and check the instrument results. No live path consumes this fit.

ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) supplies aligned performance timings. See [credits](../../../player/SOURCES.md). [ASAP](https://github.com/fosfrancesco/asap-dataset) by Francesco Foscarin, Andrew McLeod, Philippe Rigaux, Florent Jacquemard and Masahiko Sakai (ISMIR 2020) supplies the separate piano timings and mappings. Both sources and these derived timing statistics, features and fitted parameters retain [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). No source recordings, scores or note sequences are distributed here.
