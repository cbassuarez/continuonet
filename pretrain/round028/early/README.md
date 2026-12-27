# A second look at the declined repairs

**Do not add this extra solve to R028.** The [plan](PLAN.md) and [replay](project.py) cover 34 occupied hands where the original player could play, plus the B minor request with no incumbent. These cases were chosen because the initial evaluation failed. They are development data.

The projection commits prior release gates before checking collisions and tries the existing R025 lift on the first uncommitted supports. It makes one additional attempt on the original problem at the same seed, independently of the failed offers. The original motion, clock, bass, fingering, earlier release and counterpoint tests remain in force. Of the 34 attempts, 17 would still move an earlier or opposite-hand action, two needed earlier fingers, 11 missed the arrival and three lost figure coverage. Only F minor test 45 passed. Both full chords under the common tie reached at least 216 ms at each of its three joins. The [results](results.json) keep every failure.

B minor test 52 had no verified R027 or R028 performance. In the unaltered player, omitting the optional movement on the arriving fifth at both repeat ends with `light=[4]` restored a valid reading. The last note of a proposed cadential gesture had previously ended too soon for the commitment recorded in the log. This diagnosis came from the native motion verifier. Although both joins now meet the rank and tie test, the second approach lacks a full simultaneous chord on the crossing finger. The recovery is an explicit control. The default request at seed 28003 still declines.

~~~sh
.venv/bin/python -IB pretrain/round028/early/project.py local/round028/player-63e9d31926b2
~~~
