# The bow at a repeat

In Loure 71102 the player leaves 48 ms before the first B strain. The viol
borrowed 39 ms of that rest for the open D2. It then delayed the D3 another
23 ms to cross two strings. The [optional correction](../../dev/practice/viol_transition_patch.py)
ends the D2 contact 9 ms before the rest. That gives the bow 57 ms to
make the 32 ms crossing, so D3 can enter with its written bass.

Inside a form, the next bass timestamp includes the pause. Subtract that
pause before dividing the previous note into figures, then pass the pause
to the bow's rest calculation. At a signed outer join the transport adds
the pause later. Give it to the arriving hand once, including when the
first strain also reports it. Keep the bass timestamps, keyboard proposal
and transport fixed. Read the previous signed hand without changing it.

| Paired native readings | Joins | With rest | Bow contacts intruding into a rest, before → after | Earlier arrivals |
| --- | ---: | ---: | ---: | ---: |
| 34 catalog forms, 71102 and 71107 | 104 | 31 | 13 → 0 | 13 |
| Six three-pass chains, 73860–65 | 12 | 4 | 0 → 0 | 4 |
| Eight two-pass AABB chains, 73866–73 | 56 | 26 | 19 → 0 | 26 |

The catalog retained all 3,527 pitches, grips and stroke directions.
Three later dynamic requests went from strong to medium. In Allemanda
71107 the final reversal moved 311 ms earlier. In the longer AABB exercises
the changed amount of hair left on the bow affected the direction sequence
in 20 grips and the reversal count in four. Six grips changed contact count
and one changed pitch content. The 73869 return lost a short E3 between
two Cs after a 50 ms reduction of the available time. No grip changed
shape. Keep this opt-in pending listening. Contact times do not include the
recorded release tail or room.

Run `.venv/bin/python -IB dev/practice/viol_transition.py` for the
[native audit](../../local/instrument_practice/viol_transitions/results.json).
It checks both projected schedules on the same keyboard reading, actual
course tags, fret geometry, travel, idle time, signed hands and the
unchanged outcome of a no-rest comparison with identical incoming state.
Use `--refresh` to recompute all 34 keyboard controls. It verifies the
paired resources `87fa40fc3c2e` of `cb08837e124b` independently of checkout
metadata. Call `viol_transition_patch.install(files, edit)` after the bow
bar adapter only on an opt-in snapshot. The experiment changes only the
in-memory copy of `practice/string_player.py`.
