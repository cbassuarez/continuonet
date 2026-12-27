# R024 · A common key eight attacks later

I want to test whether an earlier performed release can change the articulation
of a common upper note. The comparison will hide a single resolved observation
that began eight or sixteen bass attacks ago. The written music and intervening
performance will be identical. A new key strike or sustained line must be
present in the final MIDI, and both outcomes must pass the physical player.

## Evidence and limits before the run

Reuse the existing [carry study](../../carry/README.md), its ACoRD credits,
`boundary28` weights and 55% observation time. On its fifth work, older
observations improved average subset loss from 0.791 to 0.778. Top-choice
accuracy fell slightly, two musicians lost, and the whole-player experiment
increased scalar runs, short-to-long attacks and isolated groups of five.
The present test concerns causal reach in R023. It makes no new historical,
training, listener or quality claim and stays disabled by default.

## Intervention and checks

1. Use the single frozen R023 inference graph at `50e43788b5e3`. Run a hook
   at the end of the hand solver's local retries and before hearing the slot.
   Resolve an observation only after the following bass actually sounds.
   Retain the two recent and at most eight older resolved joins within 30
   attacks. Restrict this list **before** hiding a row to avoid backfilling.
2. At one specified zero-based bass event, choose one free right-hand key
   in both grips, preferring a common top part. Reject protected preparation,
   mandatory motion, moving figures, prior orders, ornamental notes, measured
   sixths and cadence conflicts. Marginalize the fitted joint distribution to
   this key. Use the original draw indexed by seed and slot. Extend to the
   boundary or allow an early lift. Recheck the next fingering reservation.
   Let the original solver, hearing loop and verification finish the reading.
3. Verify the final contact and every observation that entered its history
   independently from emitted MIDI. A proposal, model state or changed release
   without a held-versus-reattacked result is insufficient evidence. Require
   equality of previous notes and lifts, recent sound, draw, full tempo map,
   bass, left hand and score across arms. Use an unchanged baseline clock
   on both arms if necessary. Run the same intervention with no target and
   with no eligible memory. Check literal intervals, protected motions,
   retained fingers, reset times and physical checks. Retain every decline.

## Fixed search and counterexamples

Use two eight-attack exercises in C and G minor with three statements,
one initial continuation each and one closing chord, and a short four-attack
ground with five statements. Try seeds 240801 through 240816 in order, both
lags, recording all opportunities and losses. Inspect decisions where the
draw crosses the threshold. Cap expensive replays at the first 12 crossings
per lag in score and seed order, preserving same-seed failures. Count how many
crossings give an actual changed attack and a matched prefix. Test an isolated
chord, the A-flat to G pair, a moving figure and an absent or deliberately
unavailable target. Check for extra scalar runs, short isolated notes and groups
of five in changed voices, using the earlier screen where available. Keep this
as a bounded diagnostic and report if either lag lacks a verified example.

## After the 48-case search

The C exercise and short ground produced three threshold crossings at lag 8.
Only the G minor exercise offered the sparse history needed to keep a
16-attack-old observation. None of its first 12 opportunities crossed the
draw. Extend just that exercise over seeds 240817 through 240864, unchanged,
and report both lags separately. Keep declines and distinguish this search
from a holdout. Include natural feedback and a same-clock, same-left diagnostic
on each crossing. The latter reuses the baseline tempo and left-hand proposals
before the solver, exactly as in the R023 controlled test. Require an identical
sham. Check finger witnesses and transfers until the first differing lift,
and structural grips through the destination. Identify downstream changes
separately. Check extra short contacts followed by quiet, scalar runs and
isolated five-note groups on the emitted samples.
