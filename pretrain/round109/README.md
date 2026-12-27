# R109 · Where can the player change a division?

[Plan](PLAN.md) · [Candidate probe](probe109.py) · [MIDI control](normal109.py) · [Counts by meter](counts.json)

There were 510 divisions in the final 144 R107 air readings, including 266 in eligible positions. The observer saw 6,655 attempts over retries. Taking every attempt as a musical example would count many discarded proposals. The observer predicted the first pulse grouping correctly for 257 of 266 eligible divisions after projection and inflection.

| Meter | Played | Different rhythm for identical notes | Different rhythm in same voice |
|---|---:|---:|---:|
| 2/4 | 36 | 6 | 28 |
| 3/4 | 41 | 18 | 38 |
| 4/4 | 45 | 26 | 42 |
| 6/8 | 51 | 0 | 42 |
| 3/2 | 48 | 20 | 37 |
| 12/8 | 45 | 24 | 33 |
| All | 266 | 94 | 220 |

The broader set preserves the moving rank, starting note and held status. It also preserves the destination for an unbound line or the binding to the next harmony for a bound line. Alternatives are proposals before final finger scheduling. Changing the voice is unnecessary in many of these cases. Restricting changes to the same melodic path alone would leave no compound duple examples in this panel.

Run `probe109.py`, then `normal109.py 107` with the repository Python and `-IB`. Both use the complete R107 reader and the air subset of [the matched requests](../round095/cross95.py). The 144 verified MIDI hashes were identical with and without observation. The digest of the ordered key-to-MIDI map is `1b0732fd5ecd5027591962bd0ee71a9fb01f2b44ffa8a3d3b3d3724f3004f302`. No refitting here.
