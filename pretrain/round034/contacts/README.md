# What happened to the held D?

**R034 verified all 12 previously declined requests.** Each retained the nine upper attacks of its closing figure, the seven-note extension and its exact target at tick 23040. The two generated exercises took different routes. The same seeds and related labels repeat each result six times.

| Exercise | Old support | Final support | Change outside that key |
|---|---|---|---|
| Quarters, seed 33006 | D5 cut at tick 22887 | The same attack lasts to the promised 22944 | None in the decoded notes, tempo or fingers |
| Long, seed 33007 | D5 cut at 22376 despite a promise through 22925 | Released at 21905, then struck anew at 22111 | Another release, several timing changes and five finger choices changed |

The comparison uses the [failed R033 candidates](../../round033/behavior/LIFTS.md) for diagnosis. They never reached normal playback. All timings refer to key contact, without modeling acoustic decay. Slot numbers start at zero.

## Quarters

Slot 23 still receives the early release request. It no longer cuts the D5 begun in slot 22. That restores 57 ticks, 54.34–54.43 ms. Both versions took five whole-hand attempts and simplified slot 19. The new version added no simplified slot and changed no other key, attack, release, finger or tempo event.

## Long notes

The first two full-hand attempts still carry D5 into the closing figure. In the successful third attempt the reader advances releases in **slot 10**, before it commits the extension in slot 11. D5 and A5 now end together. This leaves **145.99 ms with every key released** before the approach at tick 22080. The new D5 begins 31 ticks after the approach, 175.33 ms after its prior release. No D5 hold is recorded in this final extension. The earlier continuous support is lost. It was a commitment in the previous candidate, with no written suspension requiring it in the replacement.

Both versions simplified slot 7. The old fourth attempt and both repair orders that would cut a held D5 during slot 11 disappeared. Neither version replaced a written grip. All earlier attack ticks and pitches match, but the two releases and three earlier finger choices differ. Two more common attacks change fingers during the approach. The closing figure's attacks move by at most two ticks. Two tempo events differ, making time to the last release 8.41 ms longer. The left-hand MIDI ticks and fingers match, though the changed clock alters elapsed timing.

## Verification

[Plan](PLAN.md) · [Twelve comparisons](results.json) · [Replay](replay.py) · [Contact checks](compare.py)

The script observes each solve and the validation boundary via CPython local line events. It reads both pinned player archives in separate processes. Every rejected digest must match the earlier trace. The new performance must pass native reader evidence, MR09, key coverage, exact fingering and the physical ledger. The comparison independently checks the accepted cadence pitches and boundary, all extension releases and any crossing supports, then compares the same earlier attacks in both candidates. Detailed traces remain in ignored local storage.

~~~sh
.venv/bin/python -IB pretrain/round034/contacts/replay.py 33
.venv/bin/python -IB pretrain/round034/contacts/replay.py 34
.venv/bin/python -IB pretrain/round034/contacts/compare.py
~~~
