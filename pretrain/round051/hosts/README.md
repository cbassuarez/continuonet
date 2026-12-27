# Which bass event really returned?

For a new memory opportunity I recommend checking a **complete written statement** and the local ordinal. Retain the existing duration, free-entry, cadence, hand, and history checks. The matching event makes a site eligible. The ordinary R027 prediction uses every retained observation. Its full correction does not consume the lag argument, so pointing to a different matching event at the same site cannot by itself change the predicted value.

## Main panel

All 304 requests played. Of 199 guarded free sites, 112 corresponded to the preceding exact statement. The nearest full signature agreed in every whole-score case. Dropping local position admitted seven sites with no such return and pointed nine genuine sites to the wrong earlier event. This agreement for the full signature does not extend to separate jobs.

| Events per statement | Requests | Written positions after first statement | Exact eligible hosts | Existing 8/16 hosts | Different sampled choice with full score |
|---|---:|---:|---:|---:|---:|
| 4 | 112 | 800 | 42 | 20 | 3 |
| 5 | 18 | 115 | 0 | 0 | 0 |
| 6 | 18 | 96 | 0 | 0 | 0 |
| 7 | 29 | 252 | 2 | 0 | 0 |
| 8 | 113 | 1288 | 52 | 52 | 4 |
| 9 | 2 | 0 | 0 | 0 | 0 |
| 16 | 12 | 192 | 16 | 16 | 1 |

The baseline logged 88 offers, with seven changed draws and one accepted solution. It used an older matching statement than the nearest one at 39 positions. Of the 24 additional opportunities under the relaxed lag rule, 22 were at lag four. Only R030 index 29 changed a draw, at event 7. That change survived keeping the last four alone. An eight-observation minimum leaves only **two new sites across the 67 requests of lengths five through fifteen excluding eight**. Both are on R048 index 4, a seven-event D minor organ exercise, events 10 and 17. Both stayed free with the full score. The fixed-logit forecast totals 0.151 switches there. Across all 112 sites muting the nearest matching flag alone never changed a sampled winner. This does not imply the other flags were ineffective.

## Two positive projections with the same draw

The post hoc test in [six.py](six.py) used two original six-event R050 exercises with equal quarter lengths, two meters, five seeds and two or three passes. All 40 played. There were 51 same-position opportunities. Requiring at least eight closed observations leaves 43. At those 43, applying the existing score to the same draws projects two different winners, against 3.33 expected switches if the logits were fixed and fresh noise shared by the two options.

Both switches were plain to ornament at event 9 on seed 50102 with the same random draw. Use C major, text `C3 A2 D3 | E3:6 F3 G2`, finish `C3*3`, harpsichord, continuo, one full ornament allowance, 80 bpm, micro, two passes and either 3/4 or 6/8. The full contributions were +0.622 and +0.612. Silencing the corresponding six-back activity flag left +0.537 and +0.525, still enough to change the winner. Both changes disappeared with four recent observations or with all activity muted. No claim about one remembered gesture, sounding success or listener preference follows.

## Controls on how a return is identified

* **Repeated material in one longer statement.** [Fold](fold.py) replaced the two declared eight-event passes with a single sixteen-event score in 24 R042 jobs. All written positions matched their counterpart apart from local ordinal. Dropping this ordinal gave 31 candidate matches among 56 free sites. No declared repeat existed. The nearest exact R030 signature gave zero. An implicit ostinato could be a separate musical question.
* **Altered statement in a stream.** [Streams](streams.py) kept the actual earlier hands in twelve exposed R042 examples and displaced only the last bass of the incoming four-event statement down an octave. Their first three written events still matched. Both current eight/sixteen matching and nearest single-event matching still found slot 1 in all twelve. R050 delivered six accepted changes on the altered streams. These meet the old individual-event rule, yet all twelve fail whole-statement equality. Keep this distinction explicit when preserving existing eight and sixteen behavior.
* **Oldest versus nearest.** The unaltered streams have matching events at lag four too. The original player selects sixteen or eight when present. Across the six paired plain/stroke streams the incoming history differed only at the old observation at index 1. The later schedule differed in two pairs. A nearest-position label of four would obscure this intervention without changing the full score. Lag four is already in the recent four observations.
* **After a stroke.** [Strokes](strokes.py) exercised all eight modes on three R048 configurations including one accepted memory change. The public reader played five gestures, four of which changed the activity flag at that host only. Recomputing the twelve later unselected offers whose input included a changed flag never changed a sampled winner. Two changed which flag was at the designated lag. All eight attempted gestures on the accepted-memory job declined. Keep planning evidence attached to its original reading. Recompute the committed stream history from the actual keys. The ordered route already reserves the entire prefix through an accepted answer.

The new stream check should use the full prior statement before truncating its concatenation with the new prefix to sixteen observations. Late positions in longer statements can otherwise discard a mismatching first chord even while the measured cue itself still lies within the recurrent window. Check the current written suffix, never the preview's played notes. A finish that reuses local zero, a rest, a divided event, or an incomplete preceding statement cannot certify an intact repeat.

## Scope and reproduction

[Plan](PLAN.md) · [Counts and examples](results.json) · [Extraction](probe.py) · [Analysis](count.py)

The sealed R050 entry is reader.chains. CPython monitoring reads frame locals without changing decisions, weights, signals or controls. It retains only a draw associated with the verified first-plan row by identity, the saved noisy vector, or an identical copied log before the original eight-event floor. Every recorded R042 offer is independently recovered and checked for lag, cue, correction and winner. Counts include retained gates from the first plan before the search cap and any subsequent solver withdrawal. A prospective switch undergoes no additional solve here. The denominator consists of exposed, repeated original exercises, including reused seeds and related lines. It provides no estimate of natural prevalence. The common-Gumbel expectation sums conditional probabilities from the R030 calculation with fixed logits. Eligibility itself can depend on a draw and requests are dependent.

The main panel uses [the R050 fixed settings](../../round050/behavior/wire.json), leaving style unspecified, R048 ordinary jobs, R038 transfer, three seeds per R042 line and keyboard, and the R030 cue exercises with passes set to three. The last set preserves its two-event appended finish. Include all failures. R050's browser and audio paths were outside this test.

Run from the repository root with the pinned R050 archive unpacked beside its ZIP. The local records are separate for each job.

```sh
d=pretrain/round051/hosts
for f in probe fold streams strokes six count
do
    .venv/bin/python -IB "$d/$f.py" || exit 1
done
```
