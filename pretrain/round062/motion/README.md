# Hearing the group inside the sweep

[Playing direction](PLAN.md) · [Performer](motion62.py) · [Paired calls](run.py) · [Independent measurement](audit.py)

The player reads up to eight upper-hand attack groups from committed notes. The grouping model sees single versus joined and the previous change in the highest key. It has no access to the interface, the reason a roll was chosen or the next group. When the recorded random draw is below the forecast, it tries adding one key at a distance of three to eight semitones. The partner belongs to this chord, avoids the previous grip and next lead, leaves room for a reset and passes the same finger solver. A refused partner feeds back one played key. The next bass inherits the actual grouping. The boundary stroke, closing stroke and prepared elision have priority.

Independently, the player can take an early turn in a long sweep. A first [attempt](initial/ordinary.json) also changed a final sweep. In 2-622013, a later B lost its binding to the preceding line. The revised player returns to a full traversal when leaving the passage. On the [same case](http://127.0.0.1:8810/listen/source-r062-binding) the binding is restored. The changed rule also removes some attractive joined passages. These panels informed the revision and are regression checks.

| Measured in the outgoing performance | [Requested and ordinary](long.json) | [Ordinary only](ordinary.json) |
|---|---:|---:|
| Calls | 240 | 384 |
| Rolling passages / applied endings | 118 / 21 | 46 / 133 |
| Upper attacks as groups | 6,738 | 3,930 |
| Eligible grouping decisions | 5,968 | 3,546 |
| Partners heard / physically declined | 64 / 43 | 11 / 13 |
| Passages with partners / with several / on several bass notes | 34 / 8 / 2 | 7 / 3 / 2 |
| Leads changed / performances changed | 45 / 61 | 39 / 39 |
| Changed tempo map / changed left-hand data | 6 / 5 | 7 / 4 |
| Lost earlier commitments, supported sevenths or directed motions | 0 | 0 |

Clock and hand differences include downstream decisions after the changed passage. Written bass and registration stayed fixed. At some points a partner requires a shorter earlier release. The audit recomputes the probabilities, actual draw comparisons, context, extra keys and key-off boundaries against decoded MIDI. The second panel uses twelve harpsichord lines with seeds 622000 through 622031. Repeating seeds shares random draws across lines. These counts describe reach on that panel. They do not estimate a population rate.

The strict R044 motion check continues to report three warnings on each version. [Replaying](handoff.py) each case in [R061](handoff061.json) and [R062](handoff062.json) gives identical MIDI. At 4-622008 the right hand releases D4 and the left thumb plays C4. At 8-622002 and 8-622008 B3 goes to A3. The fifth finger plays the written bass an octave below, the right hand resolves the upper line, and all three arrivals coincide and sound for over three seconds together. The original check requires both notes on the right-hand track. Its results remain visible.
