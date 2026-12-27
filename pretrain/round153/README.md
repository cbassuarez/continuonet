# R153 · How long does one figure last?

[Plan](PLAN.md) · [Twelve bass exercises](exercises153.py) · [Measurements](baseline.json) · [Source player R152](../round152/README.md)

I hear a clear beginning and end to a sweep. The middle can keep turning, quite literally, on the very same three keys for twelve seconds. The lead comes straight from a modular index into a short order in `flow54.offer`. The release and two-note forecasts can give some of those turns different weights. Only the wave already has a way to choose a related but different route through its moving keys.

144 full-amount performances use three tempos per exercise with four initial draw classes per tempo. They deliberately favor a low initial draw to include all gesture families. 18 requests offered no roll, 16 offers declined and 110 played. All 144 performances completed. The 48 lower-amount checks completed too, including two accepted sections. These counts cannot estimate how often a player chooses to roll.

| Gesture | Sections | Grips | Lead attacks | All upper attacks | Grips ≥3 s | Repetition over 3 s | Longest |
|---|---:|---:|---:|---:|---:|---:|---:|
| Circle | 30 | 170 | 5,197 | 5,241 | 58 | 46 | 12.051 s |
| Fan | 24 | 136 | 4,029 | 4,060 | 45 | 33 | 12.299 s |
| Arc | 29 | 156 | 4,933 | 5,065 | 55 | 39 | 11.426 s |
| Wave | 27 | 143 | 4,569 | 4,627 | 55 | 6 | 5.663 s |

The last two columns use actual MIDI contacts grouped up to 60 ms from the first of each group. Measure the longest exact contiguous run of a period of three, four or six, requiring at least twelve contacts and at least three periods. Length in seconds runs from the first to the last attack. Pitch and chord membership must match. Timing and release may vary. An isolated repeated pair, any octave change, and revisions masked by a release are outside this measure. The median of within-grip median gaps was about 84 ms for each family. All six reversing brushes were in waves.

A new route should preserve the free clock, the three forms of recurring motion, the lower part, any played together contacts and all remaining cadential decisions. A completely random order would score well on the repetition count and lose the figure. I will keep listening and physical checks separate from this count.

Reproduce under the existing archive and one numerical thread. Run `.venv/bin/python -IB pretrain/round153/audit153.py 152 first`, then use `level` in place of `first`. Run `measure153.py` the same way without arguments. The source archive and all request hashes are checked when reading captures. This round ships no player.
