# R179 · Trill timing in context

This is a local listening trial on [R178](../round178/README.md). The six
ornaments are the same ones selected for the last trial. The player can
now start a trill slowly, sustain a short burst, or leave the principal
ringing before a late turn. It preserves the onset and final lift. A short
turn can run into the same key's held time. The last attack of the other
five stays fixed. Complete pairs stay on the two selected pitches.

## Timing evidence

A local analysis identified 45 likely two-key alternations in four recordings.
Two estimates of the pluck time had to agree within 9 ms. The pitch test
looked for recurring partials of neighboring keys without rounding to
equal temperament. The observations include short fragments. They can
include turns as well as trills.

The first two recordings supplied 34 observations. A regularized fit on
log intervals estimates a quick and a more gradual opening, with equal
total weight per recording. The fit also estimates a central pace and
the contrast between successive strokes. A pooled profile reduced the
normalized timing error relative to even gaps in 10 of 11 examples from
the other two recordings. That comparison tests relative timing only.
One performer supplied all four recordings, with potentially repeated
material. No listening preference follows from the error comparison.

The reader's 145 ms return threshold can constrain short bursts. Both
onset estimates placed at least one same-key return below it in 37 of
the 45 observations. Only 12 had a median return below it. Release times
remain uncertain. This build keeps both existing key reuse checks.

## Decision and scope

The score supplies meter, beat position, tempo, dance, keyboard, nearby
attacks and occupied fingers. A hand-written policy uses these to choose
the active window, number of pairs and blend of the fitted curves. The
recordings carry no meter or style labels. Trial proposals are made
before key commitment. The original native hand, signed join and score
checks still run. The exact selection weights and masks are unchanged.

Neutralizing the style term changed four of six first proposals. Removing
nearby activity changed four. Substituting compound meter changed all six.
These are isolated proposal checks. They establish sensitivity only.

All nine performances replayed. The 2,952 contacts outside the six
ornaments matched R178 exactly. All 2,844 contacts outside the 19 active
lassos matched R175. Nine alternate seed controls retained all 855
contacts. All 47 worker replies matched native schedules and digests.
All 3,004 contacts round-tripped at the saved format's 5 ms resolution.
The comparison produced distinct stereo renders in all 21 pairs. The
existing case response runs on both sides. No sound engine change or
independent string model is included. Musical acceptance remains open.

## Rebuild locally

The tests use synthetic inputs. A full rebuild requires the pinned private
R178 parent and the aggregate parameters in ignored local storage.

~~~sh
y=.venv/bin/python
"$y" -IB pretrain/round179/test_context.py
"$y" -IB pretrain/round179/seal.py --weights local/training/lasso175/fit179/shape179.json --out local/round179-check
cmp local/round179/candidate.json local/round179-check/candidate.json
~~~

Keep recordings, measurements, selections, personal parameters and the
player archive private.
