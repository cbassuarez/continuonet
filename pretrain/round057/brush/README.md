# Does the hand come back in the other direction?

**No alternating pair passed the timing and lift check.** Six fresh grips repeated with enough clearance above the same bass. All six belong to work 002. Neither attack of any of those pairs met the directional criteria. Timing a single upward spread from these recordings has a basis. Reversing that timing and treating the result as a learned rasgueado would misrepresent the evidence.

[Plan](PLAN.md) · [Counts per work, position and musician](results.json) · [Contact analysis](measure.py) · [Native test](native/README.md)

## Performed keys

Use the original local ACoRD archive, seven musicians in 175 takes of five works. [Credits and noncommercial share-alike terms](../../../player/SOURCES.md) apply. Recheck the [R048 inventory](../../round048/roll/README.md) against each note index in the archive. Require verified adjacent bass attacks. Of 16,122 bass spans, 5,706 have an eligible opening group in R022, 1,884 start fresh and 774 allow at least 960 ms. Consider upper attacks from bass onset up to 61 ms before the next bass. The selected pitch range is a proxy for the right hand. The recordings give no hand labels or evidence of intention.

| Work | Fresh with time | Rising | Any key repeated | Same three next | Within timing and fully lifted | Reversed |
|---|---:|---:|---:|---:|---:|---:|
| 001 | 83 | 43 | 6 | 0 | 0 | 0 |
| 002 | 272 | 109 | 82 | 8 | 6 | 0 |
| 003 | 30 | 14 | 1 | 1 | 0 | 0 |
| 004 | 173 | 69 | 14 | 1 | 0 | 0 |
| 005 | 216 | 76 | 43 | 2 | 0 | 0 |
| Total | 774 | 311 | 146 | 12 | 6 | 0 |

Each group must span an octave or less and sound together for at least 32 ms. A sweep must traverse the three keys in order over at least 48 ms with at least 8 ms per step. The second group must start 210–520 ms after the first, with all keys lifted for at least 50 ms. A failure of direction can reflect a compact grip or unordered playing. The check makes no general claim about strumming, other instruments, faster repeated chords, different voicings or gestures crossing bass intervals.

Allowing any consecutive starting position, including overlapping windows, yields 4,934 initial grips, 37 same-grip pairs and 21 with sufficient timing and lift. Two three-stroke groups fit the timing and lift tests, both in 002. Neither was directional. The controls count the existing three-sweep pattern, its reverse and a two-stroke return correctly. They reject an insufficient lift, missing key, insufficient overlap, substitution or simultaneous block as a directional example.

No fit passed the minimum support requirement. Works 004 and 005 remain outside estimation. The [R056 native trial](native/README.md) separately found no available opening on six new designs. The [earlier working example](../../../local/round048/continuonet-upper-strokes.wav) has three requested keyboard sweeps at 26.90 seconds. Its timing is editorial. The [R058 repair](../../round058/README.md) deals with the six declines that changed the ending.

Run `.venv/bin/python -IB pretrain/round057/brush/measure.py` from the repository root. No recording or excerpt is exported.
