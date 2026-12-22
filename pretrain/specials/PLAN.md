# Two independent special cases · S01

Use the pretrain and deepen-continuo procedures for one round in each area. Preserve every reference and listening key. The earlier 5.1c and MR08 comments about broken connections motivate checking an actual release and a landing. They supply no training targets. The named Corelli is a diagnostic. No feedback on this study yet. Keep the main studies' sealed prompts, including A major, out.

## Contrary motion

```
I want a part above a bass semitone to find its landing, while another part
can hold or move independently. Over G to F sharp in 3.12, keep G single
and let E move up a whole tone into the octave. A step up elsewhere in the
same piece need not close. I can use written bass and time values, the
proposed departure pitches and the known figures. I cannot hear the future
right hand. Teach individual parts from historical polyphony, including
held notes and uneventful steps. Compare with bass direction alone and
with the interval above that bass alone on separate works. Check where
the motion actually sounds. Stop short of recommending a reading if it
breaks a tie, weakens a figure, duplicates the sensitive note or misses the
landing. Let me hear how the two figures belong together.
```

1. Select the motion of a **specific part** across the step. A top-only proxy misses the inner E. Predict signed semitones −5 through 5, with two bins for longer leaps. This is the primary decision.
2. Measure how the closing part fills the duration before that landing. A long approach alone might explain the activity. Collect continuous written paths, preserving rests as exclusions. Do not call a melodic figure a recorded trill.
3. How to weight an internal break versus an actual ending needs independent phrase evidence. A bass interval alone cannot label a historical cadence. Defer a learned classifier of harmonic function.

Group by work before estimating counts. Reserve Dowland separately. Fit smoothed frequency models with nested contexts. Choose by work-average log loss on development only, freeze and re-read weights. Test direction alone, direction with interval, added register and written rhythm, and scrambled outcomes. Report both step directions, the descending major-sixth subset, and corpus reversals. Do not use names, editorial cadence tags, next upper pitches, future performances, or ending labels as features. Test any recovered surface paths separately from the edge model.

## Bass

```
I want a short bass ornament only where I can still follow the line.
Keep each written attack, let the principal ring again, and leave the
other hand alone. Learn placement from marked and unmarked low notes,
and check the space between actual low key attacks in ACoRD. The competing
account is that long notes alone attract signs. Compare equal seeds with
and without a left turn. Reject an overlap, an unsafe return, a misplaced
bass, a crowded low entry or a blurred semitone approach. Let me hear
whether the bass stays legible through the gesture.
```

1. Learn placement and family from notation, scoring silent opportunities as well. See the separate left-hand protocol for splits. Ensemble bass and keyboard evidence must be distinguished.
2. Estimate short neighbor timing from the training-side ACoRD 001–003 only. Use measured returns, with a grouped median and conservative physical bounds if support is sparse. A shape is a proxy for a gesture, never a hand label or a clarity vote.
3. The listener must judge whether an added attack obscures the line. Test original and rendered actions, release and register interference, and report the limits of these physical checks. Do not optimize a synthetic aesthetic reward.

## Playback budget and review

Use the unmodified player in a dedicated process. First reproduce the MR06 reference on Corelli 3.12 (122207), including both statements. Also exercise the standalone checkout. Keep the original sampler, seeds, tempo model, A415, quarter-comma meantone and sample bank. Match each arm to its own parent. The reference is the existing player. For the step arm also try the same musical protections with no learned motion and the short-context prior. For bass use a duration-only or constant rival. Verify decoded MIDI, key resets and a continuous fingering on every accepted take. Inspect upper-voice landings without credit for a matching pitch class at the wrong octave or a label with no notes. Preserve written accidentals and requested octaves. Leave simultaneous requests for incompatible notes plain or decline them explicitly.

Use the named examples and a fixed probe bank covering descending, ascending, noncadential and no-op cases. Include both short sequences and repeats. Keep failed seeds. No widening the draw budget after inspecting outcomes. Report a ceiling as such. A model is held if it fails its independent predictive check or introduces new invalid takes. Make the first short anonymous pair from the first valid changed bass passage with identical upper hand and clock, preferring a simple dance ground, then Corelli, then other probes. Keep actual case names and direction out of the question. Retain full recordings. Other changed takes are diagnostics. No default change, vote or promotion.

## Addendum before fitting · the fifth has two jobs

```
I want the fifth of the governing tonus to act as a local point of rest,
major or minor, without changing the key of the following phrase. I want
G C F over A flat to become G B D over G. Keep the upper G down while
the bass arrives below it. If the arrival calls for B flat, do not sharpen
it. Do not replace the simultaneous seventh and sixth by a 7–6 suspension.
```

The user identified this as a primary requirement. Extend the same fit to bass movements of a whole tone, fourth and fifth. Preserve the distinction between a local arrival and a passing dominant. If annotations suffice, learn how strongly a written approach to the fifth suggests an arrival from DCML labels on separate works. Report half cadences separately from local authentic arrivals. Do not infer historical function from a sonority or infer a global key from an excerpt. When the user supplies a choice, respect it. The exact four-voice example is a user rule and regression, never a training occurrence. Check natural and flat thirds, returns to the primary tonus, and explicit and ordinary passages. Distinguish a prepared, moving seventh, a retained upper key, and the simple sixth. For learned surface motion condition on the chosen two keys and compare compact, continuous voice paths by independent work count. Preserve unchanged endpoints and final clock.

## Fifth-degree annotation test

Freeze on root position triads over the **primary** fifth with exact adjacent bass attacks. Use the same work folds for Corelli op. 1 as for the part study. Keep Peri together in training. Split Scarlatti by work hash, keep Couperin together for development. Report transfer to all of Corelli op. 3 separately. Fit three classes, no HC/PAC/IAC mark, an HC mark, and an authentic mark at the local fifth. Hold the named chord quality and key region out of the predictors. Minor examples labeled HC are absent here. No odds may replace a written third. Compare clock, clock plus approach, and the latter with shuffled labels. Fixed ridge 2, no tuning. Use the full estimate as a soft weight on non-obligatory local motions only if it beats clock and shuffle on both the test and external pooled log loss. Apply the same player rules regardless of the gate. A user-specified local interpretation is authoritative within the figures.

## Earlier minor thirds

I want the ability to hear a minor arrival on the fifth in the earlier repertory. Fit only the quality of a third actually present over the primary fifth. Exclude delayed, missing, crossed, mixed and seventh-chord evidence. Use the original work split of Monteverdi, Frescobaldi and Schütz. Predict the third from home mode, written approach, clock, and next written bass motion only. Compare with constant and home mode alone plus a shuffled model. Fixed ridge 4 on slopes. Only one held descending semitone is available, so the model can inform an explicitly requested early reading but cannot by itself establish a historical half cadence. Keep explicit v and V available independently. No change to the ordinary default.

The bass study requests at most one lower pincé per complete input. Rank safe, interior, undivided half- through dotted-quarter notes with a principal of C3 or higher by the estimated probability of a mordent. Leave semitones on either side, dissonances, cadences, final attacks and occupied bass hands alone. Reject competing right attacks near the return and reject chromatic collisions. Use a fixed, conservative isolated rendition of the grouped ACoRD lower timings. The held sign model is for diagnosis only.

## Projection correction after the first diagnostic bank

The initial standalone and MR06 passes are preserved in the private study. Some grips excluded an extra F but a later ornamental line supplied that very F before E. Include the sensitive pitch in the pitch exclusions already consulted during line generation. Also test the existing minimum 20% duration on committed figures in the affected passage while the hand can still retry. Keep all weights, prompts, seeds, and the player's existing three-attempt budget fixed. Test the same bank as a regression, with no claim to a new holdout. The initial and corrected runs are separate. Keep any failures. Distinguish a change of local third over the same bass class from a second phrase ending.
