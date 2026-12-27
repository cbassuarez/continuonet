# R025 · Should the returning position move again?

Frozen before measuring the new target. Prior work includes the [bar study](../../bars/README.md), [response](../../responses/README.md), [held keys](../../carry/README.md), [R024 cue intervention](../../round024/recall/README.md) and [written placement](../../round023/practice/README.md). A support-only scan of the five written ACoRD bass sequences found few literal repeated eight-attack spans. No claim that these five works are literal grounds. Only local permissioned inputs. One CPU thread, no policy change or listening vote.

```text
I want to know whether a player moves inside a bass note when the same
position comes round again. Did an old flourish invite an answer, or did
the player leave space there next time? The player may know the score,
the last four finished gestures, and what really sounded in the earlier
position. Preserve the number of available ornaments and every light
mark. Include plain, held and empty cases. Compare recent history alone,
the actual older gesture and a plausible wrong earlier gesture. Stop if
the gain is better explained by the pace or a generally busier player.
Check literal repeated variations separately. The parent experiment will
test whether a changed probability survives as a verified played key.
```

## Choice of target

1. **Activity inside a bass span**, selected. Count a fresh upper attack in the central 20–80% of a closed interval at least 145 ms from the start, MIDI at least 48 and four semitones above bass. The timing and register guard discount entry clusters and bass reattacks. Exclude the right endpoint. This can include an ordinary moving part or a slow spread. No claim of a written sign, historical execution, hand assignment in ACoRD or an actual ornament decision.
2. **Returning contour**, deferred. A rising passage around the same place may be a structural line. Tied or overlapping voices make contour assignment a separate task.
3. **Common-key renewal**, deferred. The carry and R024 recall studies already tested a choice on an eligible prepared hand. Exact survival of a pitch is distinguishable, though it can reward forced closure. Do not use it as a proxy for activity.

## Splits, cues and leakage controls

Use MR05's aligned cells verified against the pinned ACoRD MIDI and alignment. Remove multi-figure positions. Exclude actual aligned bass attacks when counting upper motion. The prior cue is the nearest earlier eligible **written** position at distance 8–64 with the same MIDI bass, written duration, signature and downbeat/pulse class. Choose it before reading the performance. No backfill when that cue is unobserved. Use all four immediately preceding single-figure observations when available, requiring a contiguous prefix at the decision. Never substitute an older realization for a missing recent one. Count actual work, position, cue, player and take support by lag. Distinguish exact phase, figure and local-context matches from looser correspondences. Test 8, 16, 8–15 and 16+ separately wherever supported. The target uses its own future attack span only as a training label.

ACoRD works 1–3 train, 4 development and 5 test. All takes from one player and position are dependent. Give equal total training mass per work, then performer, then within performer. Score by work and performer. Refit removing each performer and each training work separately. No pianist identifiers, take labels, timing of the current realization, future contacts or memorized locations as inputs.

Use the separate R011 staff files for a genuine corresponding-position stress test. Keyboard series only, matching written beats within their annotated repeated units, with at least eight beats per statement. Discard adjacent-copy targets as marked. Center attacks by normalized beat time on the upper staff. A beat here is a written pulse and has no inferred performed clock or bass identity. Keep long distances in **beats** separate from measured bass attacks. Retain the existing grouped splits. Report direct transfer of the performed residual and a separately fitted written-only slope. Never pool these sources or use a score beat as a played decision.

## Rivals and stopping rule

Fit small ridge-logistic models by deterministic Newton steps, fixed penalty, at most 40 steps. Compare pooled rate, written duration and metric class, then four recent flags, then one old flag centered by its training score probability. Compare the old gesture against the same model with its cue hidden, the matched position from another take, and a similarly long noncorresponding earlier cue from the same performance. Add a rival with the longer preceding activity rate excluding the selected cue to test whether the old gesture merely identifies a busier player. Include a full shuffled-label refit. Report binary natural-log loss, Brier score, fixed-bin calibration, activation prevalence, feature coefficients, deletion results and individual reversals. Preserve every comparison including negative arms. The hidden condition changes only the flag, never the old cue identity or recent history. A single coefficient models the old residual. No lag-specific fitting or choice of sign based on held results.

Automatic promotion requires full strictly beating recent, hidden, and available wrong-cue controls on both held works, no worse Brier or more than 0.02 calibration-error increase versus recent, positive held gain for a majority of players, gain beyond the longer prefix rate, no reversal of pooled held gain under individual training-work deletion, and directionally consistent written transfer on held keyboard works. Any failure keeps the diagnostic opt-in. A passing result would still require whole-player contact, prefix, budget, physical, counterpoint and preference checks by the integration owner. No new UI, player, release or shared files in this study.
