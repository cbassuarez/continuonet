# R160 · A third finger stays for the turn

When the moving answer in R158 turns the hand round, a lifted key can expose one member of the chord. I tried leaving that key down briefly for its two companions. [R159](../round159/README.md) found too few comparable descents to estimate a reliable performance rate. The durations here are a [playing instruction](PLAN.md).

## What the hand can accept

On the ordinary reader, after a complete R158 moving answer, [carry160](carry160.py) identifies three different chord members within an octave. Leave the existing rising spread, simultaneous chords, first and last four strokes, crossings and cadence in place. Exact releases come from the registered hand and original gate. The first key can stay down for 32–93 ms after the third attack provided the other two are still held, there are at least 56 ms for the next return, and the extension is at least 16 ms. Gatherings start at least four strokes apart. The opportunity excludes any change to earlier voice samples.

The reader proposes the change on a fresh pass **before** the keybed commit. Local voice, bass and hand checks are necessary. The final solution also has to reproduce the old attack plan and the same fingering. Otherwise the complete previous performance stands. The verifier removes every proposed extension, recovers the former gate and independently regenerates the plan.

The old 108 development readings include 280 measured positions and 11,200 attacks. The first plan found 425 keys to prolong in 68 readings. On 14 readings it would have reassigned 19 fingers. Those readings stayed intact. The other 54 had 281 longer holds at 132 positions. Withdrawing the proposal reproduced the original MIDI. [R161](../round161/README.md) checks a reach before accepting the new overlap and retains the original finger assignment and transfers exactly.

## What reaches the ear

The [dry sample comparison](exposure.json) counts time when the third and fifth are both within 12 dB of the strongest member in the preceding R158 exercise set. That time grew by 9.050 s over 960.575 s. For the dry measurement, [compare160](compare160.py) uses actual clock and slot boundaries from [forroom160](forroom160.py), including crossings. An early alignment with relative slot positions differed at some sample centers and was replaced.

Only the changed grips need a [room comparison](room-first.json). [The renderer](room160.mjs) starts an independent stereo room for each sum, each chord role and the actual left-hand bass. It reuses the installed audio code, mapping and registered ranks and includes preceding resonance. Each 100 ms step of analysis advances 25 ms. Role levels include all their octaves. They are isolated renders, so they do not estimate masking or loudness after mixing. The complete mixes are compared separately at 44.1 kHz.

Across 469.1 s of active sound, the room gain on this measure was 775 ms. Sixteen readings gained, one lost 50 ms. The fifth exceeded the left-hand bass by 12 dB for 950 ms longer and exceeded the entire root class for 100 ms less. It gained no time above both other classes at that threshold. This leaves a much smaller acoustic change than the dry envelope suggests. At 8 and 16 dB the simultaneous support gains are 4.250 s and 150 ms. No blind preference was recorded.

## Reproduction

Run the Python files with `.venv/bin/python -IB` from the project, using the retained local archives. Reassemble with `build.py`. Use `listen160.py 160 on` and `off` for the original proposal and its withdrawal. Capture `forroom160.py` for 158 and 160, then run it with `160 --pack`. Compare using `compare160.py 160`. With the same keyboard mounted, run `node pretrain/round160/room160.mjs 160 first 8843` once and `room160.py 160` to summarize that capture. Use the retained capture for exact verification, since the browser convolver can differ slightly between renders. The full [R161 check](../round161/verify161.py) verifies both archives and the saved renders.
