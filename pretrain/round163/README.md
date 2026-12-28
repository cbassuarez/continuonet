# R163 · Where can a strum fit?

[Original question](PLAN.md) · [R161 runs](capture163.py) · [Geometry](screen163.py) · [Verdict by window](capacity.json) · [Alternative timings](space.json)

The R153 development bank contains 144 requests on twelve grounds with seeds balanced by initial draw. 110 gave a moving hand and 34 did not. The draw is an enrichment device. These frequencies cannot estimate how often a player at random will choose a section.

| Motion | Readings | Grips | Separate upper groups | Interior dyads | Full blocks at entrance | Full blocks inside | R069 reversing brushes | Long circuits over 3 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Wave | 27 | 143 | 4,569 | 52 | 0 | 0 | 6 | 6 |
| Arc | 29 | 156 | 4,933 | 116 | 2 | 0 | 0 | 2 |
| Circle | 30 | 170 | 5,197 | 23 | 2 | 0 | 0 | 2 |
| Fan | 24 | 136 | 4,029 | 30 | 1 | 0 | 0 | 4 |

The 60 ms groups here match the actual starts. MIDI contains 2,089 ordinary reversals within wave grips. Only 12 times does a key lift and then lead the other way again, always in the old three-stroke brush. The median interval between crests is 315 ms. Median time between successive attacks is 84 ms. Successive interior dyads can already make much heavier patches, so preserve their original placement. The earlier upward spread prolonged releases on 265 occasions in the wave. Reserve those as well.

## Time available before trying the hand

I want to gather a compact triad and come back from its far end. The first comparison uses six single attacks in 452–598 ms. The next places a block in the middle of seven separate attacks across 602–790 ms. The last takes nine single strikes in the same span and gathers three of them at once, so the group count falls and the key count stays the same.

| Wave design | Compatible openings | Grips | Readings | Readings with room on two nonadjacent basses |
| --- | ---: | ---: | ---: | ---: |
| Two strokes | 23 | 16 | 9 | 3 |
| Add a block | 3 | 3 | 3 | 0 |
| Gather existing strokes | 35 | 24 | 13 | 5 |

Overlapping openings are alternatives. Preliminary hand and time screens count only the first obstruction. They reserve the final eight groups, first four, other contacts near them, the earlier brush, already prolonged notes, measured voice samples and time to lift. They use a conservative estimate for the hand entering the new grip and at least 32 ms to ring after completing the return. They cannot establish that the solver can actually play the phrase. Easing just the final overlap to 2 ms would admit 33 wave grips for the gathered block. Keep the fuller ending in the first trial. The other motions offered six places combined at the original overlap and already have a different kind of moving answer.

Use `.venv/bin/python -IB pretrain/round163/capture163.py 161 first` and run `screen163.py` then `space163.py` with the same interpreter. The comparisons read the physical contacts of the single R161 player, including unsuccessful requests. No musical reference supplied in chat is in these observations.
