# Which finger can meet the next key?

**A permissible grip can still interrupt an earlier note.** In 49 changed register offers from the [fixed panel](PANEL.md), 33 cut short a contact that originally crossed the join and 27 changed at least one earlier finger assignment. The two groups overlap. The existing R023 feasibility checks passed each reading in isolation. A performance already in progress has additional commitments.

[Plan](PLAN.md) · [Observer and guard](physical24.py) · [Panel evidence](results.json) · [Focused checks](checks.json) · [Separate follow-up](search.json)

## What the model actually emitted

The sealed R023 archive supplied the same continuous-fingering model for all requests. All 186 calls in the fixed panel produced verified readings, including unchanged fallbacks. Count each MIDI digest once for a census of 124 performances, 6,599 physical key depressions and 842 bass transitions. These are engineered exercises at multiple seeds and instruments. They are dependent examples.

* At 128 transitions, a key that was inside the earlier right-hand posture remained physically down at the cut. In 124 the contact continued into the next observation while the surrounding posture changed. On D minor seed 6, harpsichord, event 1, MIDI 65 stays pressed while the outside pitches move from 62 and 69 to 62 and 70. Interior position refers to the sounding keys, with voice identity left to the independent voice analysis.
* The reconstructed witnesses contain 33 silent transfers. In the G study, seed 24011, harpsichord shift, key 55 passes from index to thumb over 40.604 ms. There is only one onset. The arrival of the thumb and lift of the index both affect clearance on their respective fingers.
* The two speed settings of the bass-leap prompt each produced 40 leaps beyond an octave. All changed fingers. The least pairwise clearance above the player's limits was 14.809 ms at 96 bpm and 14.915 ms at 144. A different issue appears in the repeated D minor ground, organ seed 24023. The thumb covers nine white-key widths from D2 to F3. It has 120.480 ms after release against the model's 114 ms requirement. The margin is 6.480 ms. Lateral speed must average at least 74.70 white widths per second over the available interval.

## Marked joins

Each of 36 inputs had a nearby reference followed by three requests. Compare the resulting MIDI to that reference. The player can decline an offer and return an unchanged take. Multiple requests can produce identical performances. The 49 changes represent 46 distinct MIDI digests.

| Request | Changed / 36 | Preserved earlier sounding commitments | Also preserved earlier fingering |
|---|---:|---:|---:|
| Shift | 24 | 6 | 3 |
| Two keys | 6 | 0 | 0 |
| Breath | 19 | 0 | 0 |

Twenty-two changes preserved earlier fingering before considering other constraints. Of the six passing the sound check, three need an earlier refingering. The other three are G seed 24017 shift on both instruments and B-flat seed 24014 shift on harpsichord. The tightest modeled cross-event finger timing margin fell in 44 of the 49 changed readings. That is a signal for review. It does not imply a collision.

The familiar C major seed 3 harpsichord breath now measures 78.139 ms of silence. Its reference holds MIDI 76 for 797 ticks across the join. In the breath proposal the same note ends 85 ticks before the cut. A comparison preserving continuing keys must decline this offer. Finger feasibility alone misses that musical change.

The [separate no-common-tone search](SEARCH.md) uses 192 further calls. In C major at 80 bpm with ornaments off, seed 24034 on either instrument yields four distinct MIDI digests with a preserved prefix and a physically distinct two-key arrival. On harpsichord the gaps are 12.60 ms nearby, 80.25 ms on the shift, 80.25 ms on the reduced grip and 90.97 ms on the explicit breath. The existing R022 classifier gives all three distant versions the label breath. The observer records reduction and silence independently. Across 24 reduced-grip requests with ornamentation off, 12 changes passed the strict checks and 11 of those reduced the original grip. Under fully enabled ornamentation, one reduction passed the sounding check and required a prior finger change. These cases demonstrate possibility. They cannot estimate general success rates.

## Contract

```python
from physical24 import analyze, guard
reference = analyze(base, keyaudit.decode(base_midi), clauses=[4])
candidate = analyze(offer, keyaudit.decode(offer_midi), clauses=[4])
decision = guard(reference, candidate, 4, strict=True)
```

Use the packaged `keyaudit`, `fingers15` and `substitution15` modules with already verified R023 or R024 takes. This observer supplements the native score, cadence, fingering and MIDI validators. It never changes a note or chooses a player.

* `contacts[i]` corresponds to `p['actions'][i]` by exact onset, release, pitch and track. `segments` splits a silent substitution into overlapping occupations of one key. For each finger the predecessor is its latest contact, which can be several events earlier. The first use has null displacement, time and speed. Positive `gap_ms` is time after release. Negative hand or bass gaps are overlap. `silence_ms` clips at zero. `attack_ms` is the time between contact starts. Integrate the exact emitted tempo map, including changes within the gap.
* `travel_keys` is unsigned lateral distance, `signed_keys` increases with pitch and `minimum_speed_keys_s` divides the former by the whole gap in seconds. These are white-key widths under the existing `fingers15.pos` geometry. Supply `white_key_mm` only when a width is known. Millimetre and mm/s fields otherwise stay null. No wrist, vertical motion, muscle load, instrument dimensions or actual trajectory was measured.
* Same-finger `margin_ms` is the smaller slack against 120 ms between contacts and 24 ms plus 10 ms per white width after release. Different fingers use the package's mirrored hand span and crossover limits. Each extra semitone of displacement requires 8 ms. `cross` gives the tightest positive displacement requirement between distinct released fingers, when one exists. `transition_margin_ms` considers same-finger and such cross-finger constraints from earlier bass events. Simultaneous span clearance has units of semitones. These cutoffs are model assumptions. The under-10-ms risk has no veto power.
* `joins[event-1]` compares adjacent bass events. For each hand, sample actual posture at both bass onsets plus 120 ms and mark whether the snapshots stay inside the available time. `held` requires a single attack before the cut ending strictly after it. `held_inner` additionally requires audible keys on both sides at the earlier snapshot. `continuing_inner` persists into the later snapshot. Repeated pitch alone provides no continuity. `L.bass_travel` checks the consecutive written bass pair even when fingers differ.
* Report silence to the first new hand attack assigned to the event, including every older sounding contact. A 45–250 ms gap with a new entrance from 75 ms early to 120 ms late and no contact across the cut is flagged as a breath. This independent flag has no register requirement. `choice` retains the inherited R022 class when present. A two-key arrival must show exactly two keys at the snapshot and the same two throughout the first slot's set of touched pitches. `guard` counts a reduction only against an original set larger than two. Later expansion to more than two simultaneous keys is `late_fill`.
* Require an explicitly marked join. Preserve the clock, left hand, score, registration, active key endpoints, all earlier attacks and sounded resolutions owed across the cut. The only earlier lift permitted is an unprotected place or spread contact from the final slot making room for actual silence. Decide on it before that lift. `strict=True` additionally vetoes changed prior finger occupations. A transfer straddling the cut uses both fingers at that instant. Its later lift is retrospective. A future transfer cannot itself force a different prefix. A commitment check on solved alternatives is distinct from a causal prediction. Never feed final assignment, release or future posture information into a predictor for that same event.

## Reproduce

From the checkout root, with the [sealed parent](PLAN.md) present

```sh
.venv/bin/python -B pretrain/round024/physical/check.py
.venv/bin/python -B pretrain/round024/physical/panel.py
.venv/bin/python -B pretrain/round024/physical/search.py
```

Each run checks the ZIP and manifest, unpacks a private copy and uses a single-threaded isolated Python worker. The focused suite tests invalid keys and fingers, overlapping and reattacked notes, broken resolutions, tempo changes, mirror leaps and an exchange from the archived `substitution15.test` fixture. A separate new repeated-score probe at seed 24209 was rejected for weak figure coverage. Seed 24210 supplies the successful action-order and R024 trace compatibility test. Both outcomes are retained. No listening vote or keyboard trial took place. See the [R022 movement credits](../../round022/movement/README.md) and [player attribution](../../../player/SOURCES.md) for the inherited model and its limits.
