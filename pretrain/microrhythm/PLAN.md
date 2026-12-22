# MR01 · What happens between two arrivals?

Two independent pilots on the R008 checkout at 7d2abf2. No edits to the shared reader, release policy, recall policy, source archive or earlier reviews. No approval is inferred from earlier choices. Reserve the G minor ground with a held fourth and Couperin's eighth prelude for future confirmation.

## Musical and training questions

```text
I want the player to choose the second attack in two written croches,
and separately in smaller divisions. Keep the first attack and arrival,
the harmony and the room the other hand has to move. Learn French
eighth-note inflection from harpsichordists' published means. Use played
upper subdivisions, including near-even and reversed pairs, to test what
can be learned for faster lines. Compare with even time, a single mean
and the current gavotte rule. Stop if the timing cannot survive the hand
or the smaller values merely inherit the same lilt. Let me hear a line
moving between these two scales of motion.

I want a long alternation to be able to wait, hurry, wait again,
then change its neighbor without losing the destination. On a return
over the same bass, the same keys need not gather at the same speed.
Keep pitch order and the span already offered to the hand. Learn from
all qualifying recorded trajectories, including even and slowing cases.
Use only the planned keys and extent, never future played contacts.
Compare with even spacing, a simple ramp and the incumbent on withheld
players. Stop if advantage disappears in playback or an arrival is lost.
Let me judge how the figure gets to the following note.
```

| Decision | Audible distinction and evidence | What a proxy could reward | Simpler explanation |
|---|---|---|---|
| Second note of a pair | Is the following quarter still on time after a leaning eighth or a light sixteenth? Separate grouped gavotte observations and actual key attacks. | Dotted writing or two voices masquerading as long–short | One fixed fraction for every subdivision |
| Internal attack path | On C–D–C–D–C–B–C, one hand may linger on C before gathering, or move immediately. Keep the bass and any suspension's resolution. Compare successive gaps of identified pitches. | Short fragments favor one broad opening and peaks can mix voices | A single linear ramp or the available time explains the effect |
| Whether to add another turn | A late return versus a moment of repose before the next harmony | Detector cutoff learned as an ending, or mere density | Leave the inherited choice of length alone |

Fit the first two separately. The third stays in the queue. The user's spacings illustrate possibilities and supply no numerical training targets. The score, inferred pitch path, played timing and a listener's judgment are separate observations.

## Frozen comparison

* One fit per decision, no tuning against test data. Seed 122201. Use Python 3.14 and NumPy 2.4.2. Derived artifacts go under local/rhythm/micro-01. The linked training workspace is read-only.
* Croches use leave-one-performer-out prediction of the two marginal tables of mean ratios in Moelants (2011), figures 3–4. Fit the additive position and tempo deviations with shrinkage. No joint observations. Compare an intercept, R008's published mixed-instrument prior and a position ablation. Include a permutation control. Refit on all eight for diagnostics. Treat transfer outside duple gavottes as exploratory.
* Smaller pairs use ridge (penalty 8) for signed midpoint deviation, on binary inferred upper pairs in ACoRD 001–003. Compare with 004 then 005 and a separate check on Couperin recordings. Never call an inferred subdivision a signed French instruction. In explicit unequal mode allow a nearly even split but keep the long note first. Report raw and constrained predictions separately. Preserve near-even and reversed observations, log bass pairs separately. All of Stith's L'art de toucher and Schröter stay outside fitting. Evaluate with and without metric position. A single dominating work limits generalization.
* Ornament timing uses the V20 performer partition and only the new core observations. One weighted ridge (penalty 4), centered log gaps within a planned figure. Each training player has the same total weight, each of their gestures the same weight. Compare with equal spacing, a fitted linear log ramp, shuffled internal order, the player's existing clock with observed and recursively generated prefixes, and a position-only fit without neighbor changes. Use held-player mean squared centered log error, root after averaging. Show split, length, pivot and player breakdowns. Older releases have used some of this material. Reserve external tracks from training. Describe how often gaps actually contract, reverse or spread. Check coherent residual draws separately from mean prediction.
* In the isolated player, preserve the inherited planned extent and choices up to the intervention. Compare baseline, pairs only and ornaments only with identical prompts and seeds (122201–122204 on a repeated C ground and a short sequence). Include no-op controls, verify endpoint and key reset, held notes, figures, cadence, hand, actual encoded MIDI and first divergence. Count losses and floor pinning. Keep failed seeds. No rerolls. Any new loss, worsening of the main held-out error vs a simple control, or lack of output effect holds that head. Do not combine or promote on the strength of a metric.
* Listen first to the earliest repeated-ground ornament with at least five attacks and 20 ms interior displacement, unchanged notes and surrounding attacks. If unavailable or held, use a fixed contextual demonstration of the supplied shapes instead, matched in duration, pitches, release rule, registration, room and level. Keep complete runs. A single blind pair only if meaningful. No listener label exists yet.

### Implementation notes before fitting

The smaller-pair head uses meter, directions and step widths. The French prelude rows are all external, even where the same harpsichordist supplied other pieces for the acoustic fit. For straight three-note ABA figures, use a separate smoothed two-gap shape from actual ACoRD upper key contacts, works 001–003, if recoverable. Require a test against even placement in 004 and 005. No overlap with the two-gap training rows for divisions. Ambiguous acoustic ABA cases stay visible only. Preserve the first and last attacks of every retimed figure. Draw one whole residual curve per acoustic gesture at 0.65 strength. A projection that pins most gaps to 84 ms leaves the original timing in place. The main acoustic fit predicts log shape only, with no input from a prior performance. A direct pivot must have an oscillation on both sides. A doubled pivot is an extraction diagnostic only. A fixed-extent study cannot learn when to add, drop or prolong a note.
