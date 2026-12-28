# R178 · Trill sustain

This private revision starts from [R176](../round176/README.md). The intervening
R177 experiment moved the arrival earlier and extended the hold. That shortened
the active shake. R178 restores the original span heard on R176, including
the first attack, arrival on the principal and final lift.

## Musical decision

The trill can gain complete pairs of the same two adjacent pitches within the
selected gesture. It accelerates slightly into the last two or four attacks.
The active interval stays fixed. The proposal respects key travel, detached
thumb movements, registration and the sounding hand. When a pair would crowd
the next key reset, the proposal can reshape the existing strokes alone.

Only an exact match to a reviewed R176 hand can trigger this path. It runs
before native commitment. The reader checks the entire hand, including lifts,
the held voices, the bass clock and signed continuation obligations. The
normal R176 path remains available if the new proposal fails. The original
fit coefficients are unchanged. The new strokes carry no extra rating.

## Results and limits

Six reviewed trills kept their exact timing boundaries. Four gained a total
of seven complete pairs. The other two kept their attack counts. Two earlier
subdivision changes were withdrawn after listening. The other 13 R176 choices
remain intact. The original 2,844 contacts outside the 19 affected groups
match the unadjusted reader. All 855 contacts on nine alternative seeds
matched as well.

All 47 worker responses matched the native schedules and digests. All 3,014
issued notes survived saved replay at the existing 5 ms grid. The comparison
page produced distinct stereo renders for each of the 21 pairs. The timing
checks and acoustic measurements are development evidence. The revised
phrasing still awaits listening review.

The recorded instruments, soundboard response and room are the same in both
versions. The existing case return can gain or lose energy as attacks move.
It does not model coupling of the individual strings separately.

## Reproduce privately

The synthetic tests use no listener data. Rebuilding requires the exact
private R176 parent and the revised parameters in ignored local storage.
Run from the repository root with a fresh destination.

~~~sh
y=.venv/bin/python
"$y" -IB pretrain/round178/test_sustain.py
"$y" -IB pretrain/round178/seal.py --weights local/training/lasso175/fit178/approved.json --out local/round178-check
cmp local/round178/candidate.json local/round178-check/candidate.json
~~~

Keep the listening records, parameters, recordings and personal archive private.
