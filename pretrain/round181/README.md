# R181 · Over-legato in the harpsichord hand

Private listening trial over [R180](../round180/README.md). A finger may
stay down while two more chord tones enter. In a moving line the earlier
note can linger briefly under its neighbor. A later key release lets the
existing samples and shared case continue to speak. The attacks, room and
case gain stay fixed. These are performance rules chosen for an audition.
Ringing strings in a recording do not identify the instant a finger lifts.

## How the player decides

Start with the ordinary unissued reading and its actual finger assignments.
Consider only nearby right-hand contacts within one simple harmony. A roll
can gather three different keys if all three belong to the harmony, fit in
an octave, and arrive within 400 ms. The earliest finger may linger up to
108 ms beyond the third attack, bounded by the other two releases and 430 ms
total. Elsewhere, try up to 48% of the gap or 85 ms for a consonant pair,
19% or 32 ms for a passing note. Preserve obvious breaks, alternating
ornaments, existing directed gestures and protected history samples.

Allow time to lift, move and repeat. Check the native hand, including its
moving voices. Drop conflicting offers and try the remaining set in the
ordinary player before the keyboard commits each group. An unchanged later
block or spread can recover the original draft attack within 18 ms. Discard
the entire rehearsal if the issued result changes an attack, a pitch, an
unrequested release, fingering, registration, harmonic plan, clock or
promised exit. Keep the parent on any unverified proposal.

Existing personal rules have priority. Exact original listening schedules
are excluded from the general rule. No feedback was extended outside its
selection. The organ, existing trill policy and synthesis are unchanged.
No taste weights were fitted.

## Checks

On 54 harpsichord readings of ten short exercises, a uniform 26 ms overlap
target under the same guards extended 48 notes in 18 readings. R181 extended
202 in 25 readings. In the other 29 the player had no viable edit in 12 and
rejected 17 rehearsals. All ten organ controls were unchanged. Counting
wall time with three or more distinct right-hand keys depressed, the uniform
rule added 1.08 s across the set. R181 added 8.07 s. This is a measure of
overlap. It cannot establish musical preference. These exercises were
examined during development.

Of the 202 later releases, 155 gathered chord tones, 46 connected lines and
one connected two tones of a roll. The C-major comparison gained 13 windows
of three-key contact totaling 424 ms. The existing simulated case return in
that passage rose about 0.92 dB over the affected interval. The stereo mix
rose 0.25 dB. This is an offline browser measurement, with no physical
measurement of an instrument.

The 64 browser worker replies matched native digests and schedules. All
2,488 contacts survived the saved-take codec within its 2.5 ms rounding
bound, including every changed release. Seven paired stereo renders differ.
Eight two-request continuations retained their entry commitments, and eight
plain controls were identical. Nine prior listening performances retained
their exact R180 replay records. Eight focused tests cover reach, moving
lines, scope, history and fallback.

The second rehearsal costs time. The median single native harpsichord
request in this run went from about 100 to 162 ms. This was a local timing
observation under variable load. Holds are limited to a single harmony and
right-hand passages. A finger that must move or a different later decision
can prevent a whole reading from changing. Awaiting human review.

## Local reproduction

Run `.venv/bin/python -IB pretrain/round181/test_hold.py` with the private
R180 parent installed. The builder accepts the private list of protected
original schedule digests through `--protected` and an output directory
through `--out`. Both the parent and the resulting archive contain private
material. Keep them and all listening records local.
