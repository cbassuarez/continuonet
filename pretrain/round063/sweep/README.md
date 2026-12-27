# The hand, the bass and the running clock

[Playing request](PLAN.md) · [Motor](motor63.py) · [Voice targets](landing63.py) · [Decoder check](compare.py) · [Variation](variation.json)

The existing elapsed-time planner decides how many strokes can fit, when they start and when this grip must be left. Preserve the first and last stroke. Between them the three most recent played gaps inform the next interval. The short variation and a slower curve use separate seeded draws. Ease from one speed to another over intervals of 215–585 ms, independently of the pulse. These are choices for performance. The curve is continuous through changes of harmony. An interval can bend by moving its endpoint up to 58 ms from plan plus tick rounding. Connected and close grips reduce the amount of motion to 55% or 25% when the hand has less room to release. Carry the actual four most recent attacks, the passage clock and the next scheduled position across the bass.

Keep independent strokes over 60 ms apart, keep enough time to repeat a key two attacks later and check the bass hand's next physical contact. Reject infeasible grips in the same solver. The occupied voice, present harmony, destination and legal physical contacts take precedence. The landing rule protects already promised pitches in later untouched slots. An ordinary placed key up to 105 ms late can join the downstroke when this grip passes the existing feasibility check. A deliberately spread chord stays spread. The established seventh and its arrival retain their own solver.

## Results in delivered MIDI

| Panel | Calls | Rolls before → now | Changed | Joined groups | Crossings by neighbor or repeat | Lost previous gestures |
|---|---:|---:|---:|---:|---:|---:|
| [Ordinary](ordinary.json) | 384 | 46 → 48 | 48 | 19 | 11 | 0 |
| [New seeds](fresh.json) | 384 | 42 → 44 | 44 | 50 | 6 | 0 |
| [Prior mixed requests](long.json) | 240 | 118 → 118 | 118 | 66 | 29 | 0 |

The new seeds were also used to check the fourth attempt. Treat all three as development evidence. All 14,577 attack groups were traced through performed contacts. A joined group can gain or lose a partner as the time to let go changes. Bass attacks and registration agree throughout, while releases and the subsequent tempo response can differ.

The matched ordinary comparison has 136 cells of moving notes. The median within-cell gap goes from 84.40 to 84.10 ms. Its interquartile width goes from 6.16 to 15.32 ms. The median range of a four-gap running mean goes from 9.70 to 29.28 ms. In 272 disjoint twelve-stroke windows these latter measures move from 5.46 to 13.39 and 5.44 to 14.99 ms. On the other seeds the corresponding whole-cell changes are 6.38 to 15.66 and 10.04 to 26.03 ms. In an isolated clock test over 600 spans, broadening the distribution alone takes the four-gap range from 9.86 to 22.95 ms. Adding the slower curve takes it to 26.15 ms, with similar overall width. The [stress test](../stress.json) exercises timing only.

All six exceptions to an earlier right-hand-only test were also present before. [Replay](handoff.py) verifies the upper resolution, the left thumb receiving the descending voice over finger five and the simultaneous sounding time. [Before](handoff062.json) and [after](handoff063.json) include the four additional rolls. In these, six old key targets inside the new moving passage or its immediate landing were replanned. All outside targets remain. The comparison checks the bass, physical motions and written seventh coverage for these four separately because the previous ordinary summaries omitted unused contact data.

## Earlier attempts

1. [Unconstrained](initial/ordinary.json) pacing exposed quick returns, bass collisions and lost destinations. Fixing individual strikes would have required rewriting already played material. Keep the density and endpoints of the existing clock.
2. [The second attempt](second/long.json) still displaced previously playable passages. A B-flat grip was allowed to omit F. The actual violation was an added G outside the permitted sonority. Releasing an earlier sweep too soon had changed the hand state.
3. [The third](third/clock063.json) protected possible two-step returns at a bar and let the lighter touch continue to the exit. A previously bound note arrived late under a tempo change, leading to another choice and a refusal in one timing test.
4. [Blanket protection](fourth/ordinary.json) of later targets interfered with the retained seventh and the articulation of an intentionally spread chord. Narrowing the protection and leaving those grips to their existing rules restored both. [Unit checks](test63.py) cover those boundaries, curve continuity and the timing-study permutation control.
