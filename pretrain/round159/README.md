# How long can I leave the chord down?

[Plan](PLAN.md) · [decision before transfer](LOCK.md) · [synthetic comparison](capacity.json)

I found quite a bit of evidence for assembling a chord from below. A descending roll that keeps going is another question. Among the continuing chord triples in the three fit works every single one rose. A new release rule fitted here could mistake a quiet ending for a virtuoso turn. There is no change to any learned parameter.

## Recorded key releases

Use the pinned ACoRD files under the existing [research conditions and attribution](../../player/SOURCES.md). The [screen](observe159.py) reconstructs the R066 work and anonymous player counts at widths 12, 24 and 36 ms, then repeats the analysis with no key-duration threshold. It uses only upper contacts within one written harmony. Each observed group is inside the bass, with restrictions on simultaneous note count, span and boundary. The next onset must come 63–236 ms later within the same harmony to count as continuing. It can be a chord or a single note. A triple consists of three distinct single strikes inside an octave with adjacent movements of one to nine semitones. A pair can include grouped attacks, with distinct members across groups. All pitches under consideration belong to the written harmony, including the bass class.

The table uses onset geometry alone, at 24 ms. Entries show occasions with **all** keys still down 32 ms after the last onset divided by all such occasions. A place is a score location. The observations share players, passages, takes and neighboring contacts.

| Work | Ongoing pairs | Descending pairs | Ongoing triples | Descending triples | Different places with triples |
| --- | ---: | ---: | ---: | ---: | ---: |
| [001–003](fit-roles.json) | 253/262 | 6/12 | 8/8 | 0 eligible | 3 |
| [004](004-roles.json) | 327/337 | 20/20 | 88/96 | 4/4 | 24 |
| [005](005-roles.json) | 123/132 | 9/13 | 5/9 | 1/2 | 8 |

At 80 ms, all-key holds in triples are eight, 85 and five. All four descending triples in 004 belong to one player, in only two places. Over the two prior check works the support differs substantially. Observation of a next attack does not imply the player must let the first one go. The [contrast](compare159.py) replaces every release by 76 ms and requires the same onset-based selections and covariates. An earlier duration-dependent comparison is documented in the lock. The other two works were exposed in R066. These are transfer diagnostics only.

## Model hand before and after the moving answer

On the 260 changed grips from R153 I compared each possible 32 ms overlap within an octave on the same harmony. Exclude a simultaneous partner within the assessed group. A return needs at least 56 ms reset after release. A new hold has to avoid the outside four attacks, existing R066 changes and the inventory samples of the voice and memory. Count a single earliest impediment. The result is a time budget, before the actual hand solver.

| Contact | R152 held | R158 held | R158 short for reset | R158 time available |
| --- | ---: | ---: | ---: | ---: |
| Two keys | 8,490 | 8,165 | 1,636 | 0 |
| Three keys | 976 | 641 | 4,125 | 1,497 |

Of 426 prior triple holds missing at the same index, 170 now have a different shape, 54 need the key too soon and 202 have time to gather the chord again. There are also 91 new holds. No separate collision with the same assigned finger was found after the preceding screens. All 646 lost pair positions require a reset. The altered three-contact windows with time remaining include 264 descents, 515 changes of direction and 21 ascents. 800 total. In these windows the first key's existing end agrees exactly with the native gate on the first interval. This makes it possible to reconstruct the old release from the attack plan.

Run each Python file with `.venv/bin/python -IB`. Use `observe159.py` and `compare159.py` with each argument `fit`, `004`, `005`, then `space159.py` with `152`, `158`, `compare`. The duration tables contain no absolute pitches or raw performances. The synthetic reader's complete working traces and anonymous contact packets stay in ignored local research storage.
