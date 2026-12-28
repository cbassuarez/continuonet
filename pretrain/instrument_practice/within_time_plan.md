# Extra time at the same written place

## Decision before measurement

> I want the player to consider an extra pitch when the same bass note
> will last longer, while preserving quiet support. At the instant of
> entry it can know the written span and earlier played intervals.
> Compare all takes of one player at exactly the same score attack,
> including equal outcomes and silence. Fit differences on ACoRD
> 001–003 and challenge them on 004 and 005 separately. A previous
> pattern of activity or practice across takes might explain the
> difference. Stop if the earlier clock fails to improve either work.
> For a later listening check I would hold the score, initial grip and
> performer fixed and ask whether the slower reading allows a moving
> part while leaving the landing alone.

Choose **a new pitch in the interior**. A spread chord can produce a
late new pitch without an intended division, so measure a proportional
window as well as one with fixed margins. Two other choices remain
open. The order of notes in a turn can be estimated from a neighbor
and return, but arpeggiated chords can mimic that path and the earlier
[turn study](span_report.md) found little transferable evidence.
Renewal of a plucked note can be measured by a repeated depression,
but the player may just be reinforcing a repeated bass. See
[repeated contacts](pedal_contacts.md).

## Fixed diagnostic

* Use the existing ACoRD archive, score parser and alignment cache.
  The archive documents seven players and five takes in each of five
  pieces. There is no assigned tempo in its README. A different take
  can change tempo, interpretation and accuracy together. Estimate
  associations only. There is no independent label for intent or a
  right-hand voice. Keep this outside the player and all pending reviews.
* Keep each contiguous written bass interval with two verified ordered
  anchors and a positive time difference. Include all registers of bass,
  all numbers of figures, no upper part, rests in the upper part, tiny
  intervals and very long intervals. A written bass rest breaks a span.
  The last note lacks a following anchor. Report these exclusions. Check
  each manual bass alignment by index. Each player has one manual take
  per piece, so also report pairs with one manual anchor set.
* For a candidate upper entry use a non-bass pitch class at MIDI 48 or
  higher and at least seven semitones above the written bass. Omit aligned
  bass events. Count a fresh class absent from the earlier upper contacts
  in the span. Require a different upper class already heard, initially
  sounding or arriving at least 45 ms earlier. A delayed lone chord and
  a repeated key alone cannot create an extra moving voice. Count one hit
  per interval in the interior starting 170 ms after the bass and ending
  80 ms before the next bass. Score empty windows as zero. Also check
  20–80% of measured time, exact-key renewals as a competing effect and
  spans with at most one written figure group. Include all positive
  duration MIDI contacts. Never use a release time as a clock input.
* Match every pair of available takes by work, player and score index.
  Predict the difference between two binary outcomes. Equal outcomes
  contribute zero differences and stay in the squared error. Average
  over pairs within each score location, locations within player and
  players within work. This controls the written value, bar position,
  figure, piece and identity exactly. Written length cannot vary here.
* Use the median of at most eight recent verified seconds per quarter
  ending strictly before the current bass. Skip the adjacent interval to
  avoid a shared timestamp. Use 750 ms when unavailable, clip this pace
  estimate only to 160–2500 ms and multiply by the written span. Prior
  activity over the same earlier intervals, missing history and take
  index are rival inputs. Use log base two for both projected and actual
  duration. Actual elapsed time is a hindsight comparison only. Check
  whether the lagged clock predicts this elapsed difference in the
  first place. Alignment and anchors are retrospective measurements.
* Use one deterministic weighted least-squares fit per contrast. Give
  each training work equal mass and add ridge 0.0001 to the slopes.
  Compare zero difference, earlier activity and take controls alone,
  clock alone, controls with clock, controls with cyclically displaced
  clock among each player's available takes, and controls with elapsed
  time. Hold out both other works for every fit. Report per-work errors,
  player reversals and the signed difference in movement rate between
  longer and shorter takes. Keep all places with a measurable time
  difference regardless of size in this descriptive contrast.
* The projected clock must have a positive coefficient, beat the three
  rivals (zero, controls, displaced) in each reserved work, beat controls
  for at least five of seven players in each, and preserve the direction
  under proportional margins and at most one figure. Require lower
  time-prediction error than controls in both works. Report hindsight
  separately. The same players recur across works. Neither a pass nor
  a strong hindsight association warrants deployment or fine-tuning.
  No retry or selection using the diagnostic results.
