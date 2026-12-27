# Earlier MR09 refusals after the terminal-key repair

Twelve unadjusted requests from the [older R031 panel](results.json) still decline on [both](repair-before.json) [R033 snapshots](repair-sealed.json). These are two generated exercises, each tested in 3/4 and 6/8 with three matching style choices per meter. They have no explicit upper study. The reader rejected the candidate in every case. These diagnostics are separate from the 159 verified [delivery checks](DELIVERY.md).

**The shortened key was already sounding when the cadence began.** In all twelve final rejected takes the last trill key reached tick 23040, every extension ended as specified and the destination sounded. A different upper contact, MIDI 74, lost part of its promised duration. The failed assertion was `mr09.py` line 417 each time.

| Exercise and seed | Trigger reported by the finger solver | Operation in voice15.py | Slot | Required to tick | Cut to tick | Loss |
|---|---|---|---:|---:|---:|---:|
| Long 33007 × 6 | no continuous fingering at 22385 | order15 line 282 | 11 | 22925 | 22376 | 517.017 ms |
| Quarter 33006 × 6 | no continuous fingering at 23040 | early15 line 274 | 23 | 22944 | 22887 | 54.336–54.426 ms |

The [read-only trace](lifts.py) records each instruction before and after the write. It keeps writes belonging to the **same Python row object** in the failed take and links each job to the retry request on the same player's log. [Per-case records](lifts.json) include the encoded digest, tick, pitch, actual old and new release, and scheduling attempt. All indices below are zero-based.

* For the long line, the contact began at tick 20174. On attempt 2, `conduct` line 55 requested a new release nine ticks before the finger obstruction. The resulting support now ends before the extension even starts. An earlier key of the closing ornament also shortened, which its own positive-duration rule permits.
* For the quarter line, the attack was at 21205 or 21206. The obstruction on slot 24 triggered `conduct` line 59 for slot 23. It advanced eligible releases to 146 ms before the slot boundary. The request arose on attempt 0 in five cases and 2 in the gigue variant. The local finger solver's line 304 made none of the twelve failing cuts.

## Release constraints to preserve

The validator in the final snapshot enforces the following conditions on emitted MIDI. The counts below cover rejected attempts and repeat related observations.

| mr09.py | Required contact | Observed |
|---|---|---|
| 399–400 | Every played close07 upper onset and key has positive duration. Its final key reaches at least the promised end. | 18 of 18 played groups passed |
| 415 | A clausula09 lands a positive destination at its boundary. The preceding key ends exactly there. | 12 of 12 passed |
| 416 | Every key in the extension retains its exact recorded release. | 84 of 84 passed |
| 417–418 | Each held_at_start attack and pitch remains sounding through the lesser of its original release and the boundary. | 0 of 12 passed |

Keep obligations by onset and pitch across earlier slots, including the written hand identity for physical verification. Apply the release floor to replayed shortening orders, blanket early releases and the local and whole-phrase search. The existing `commit33.required` recognizes only the terminal key of a played close07. Protect the exact extension stops as well. An incompatible candidate should yield to another valid gesture or a simpler reading. Preserve the final validator.

~~~sh
.venv/bin/python -IB pretrain/round033/behavior/repair.py --before
.venv/bin/python -IB pretrain/round033/behavior/repair.py
.venv/bin/python -IB pretrain/round033/behavior/lifts.py
~~~
