# Why only two changed viol grips?

**Catalogue version.** All counts and event numbers here refer to the earlier 16 forms with 1,155 bass events, before the [Bourrée, Gavotta, Passepied, Rondeau and Siciliana revisions](../../dev/practice/SOURCES.md#where-to-listen). Rerunning the audit reads the current scores.

The [matched hand comparison](HANDS.md) changed only two of 1,192 grips across the 16 complete forms. Both added an upper note. The same MIDI pitches could be played on different strings in **959 grips**. When the pitches and incoming hand were fixed, the first and refitted rankings both picked the lower sum of fret numbers in every one of those cases, without ties. The new fit reproduces the movement rule closely, but that rule gives higher stops little chance in this music.

These are observations of the local player at seed 71102 with the separate course response disabled. They concern 62 distinct pitch tuples, with repeated strains counted as played. They provide no independent judgments by viol players.

## Which alternatives have recordings?

Enumerate positions for the entire pitch tuple. For two notes, require neighboring strings and an admissible left hand. Compare the first bow stroke’s requested dynamic layer against the [bass viol bank](viol_bank.md), using the [player’s sample selector and tuning](../../dev/practice/strings.js). A direct match requires the exact course and fret for every note. The bank’s mapped layer may group nearby original dynamics. Two direct choices must select different source files.

| Per grip | Single | Double | Total |
| --- | --- | --- | --- |
| Projected | 986 | 206 | 1,192 |
| One playable position | 144 | 89 | 233 |
| Two playable positions | 842 | 117 | 959 |
| Both positions have the same target frequency for each note | 701 | 66 | 767 |
| Selected position has direct samples | 714 | 84 | 798 |
| Alternative has direct samples | 842 | 117 | 959 |
| Both positions have direct samples | 583 | 29 | 612 |
| Both direct at the requested layer | 391 | 16 | 407 |
| Both direct at the requested layer and same target frequencies | 310 | 6 | 316 |

A tied fret can move the alternative by as much as 13.686 cents. Equal target frequency here means a difference below 0.001 cent on every note. The count of 316 is the most controlled basis for comparing recorded course color. It still permits differences in the original player's attack and pressure.

Counting every emitted attack, including bow renewals and upper lifts, gives a separate denominator. Of **1,487 attacks**, 1,062 select a documented match to the requested position, 377 select a source without course evidence and 48 select a different documented course. Of the direct matches, 751 also match the requested layer. A missing label leaves the original string unknown. The alternative sample’s availability by itself says nothing about whether higher fingering is preferable.

## Transfers

Of 1,192 grips, 380 use only open strings, 811 require stops in the first four frets and one requires the next frame. The scheduler moved between established frames twice. Its four other changes of neck coordinate were first placements after open starts.

There were 1,176 changes between adjacent grips within pieces. The bow stayed in the same plane 325 times, including 48 unchanged grips. The other 851 involved a change of plane, 252 by more than one course. A double stop uses the midpoint between its two strings. No transition was marked as slurred in this baseline.

| Positive estimates only | Count | Median | 95th percentile | Maximum |
| --- | --- | --- | --- | --- |
| Bow crossing | 851 | 16.00 ms | 40.00 ms | 64.00 ms |
| Frame change or reused finger transfer | 134 | 14.06 ms | 32.11 ms | 32.86 ms |
| Delay to actual attack | 373 | 4.36 ms | 23.00 ms | 39.00 ms |

The [scheduler](VIOL.md) can move the bow and hand together while crediting the previous release gap. The rows cannot be added. For each of the 612 paired recordings, keep the immediate neighbors fixed and replace only the middle grip. This reduces total travel across strings in 108 cases, leaves it unchanged in 188 and increases it in 316. It increases the simple two-edge hand transfer estimate in 498 cases and never decreases it. That estimate omits seating a new finger and carrying a frame across open strings.

## Staying on one string

In 19 cases the alternative removes an entire trip to a neighboring string and back. Eleven preserve both the requested mapped layer and the target frequency. [Christopher Simpson, The Division-Viol, part I](https://www.musicologie.org/ancien/1987/1310130127.pdf#page=16) describes taking the same written note on another string for ease or order of fingering. [His next page](https://www.musicologie.org/ancien/1987/1310130127.pdf#page=17) recommends leaving a finger in place until another action requires lifting it. This motivates checking the sequence around the note. It gives no automatic preference to an open string or to avoiding every crossing.

All 19 have the hand initially in first position. A four-fret window must contain every stopped fret. A zero needs no finger. The table lists every center by its zero-based event in the expanded form. The alternative changes only the middle note.

| Alternative frets | String | Frame covering three notes | Piece and event |
| --- | --- | --- | --- |
| 0–4–0 | C | 1–4 | Allemanda 18 |
| 0–4–2 | C | 1–4 | Allemanda 71 |
| 2–4–1 | C | 1–4 | Sarabanda 51, 68 |
| 0–5–2 | C | 2–5 | Allemanda 45, Bourrée 52 and 76, Gaillarde 26 |
| 0–5–3 | E | 2–5 | Gavotta 19, 29 |
| 0–5–2 | E | 2–5 | Sarabanda 43 |
| 3–5–3 | E | 2–5 | Siciliana 47 |
| 0–5–1 | E | Needs a shift | Bourrée 6 |
| 1–5–3 | E | Needs a shift | Rondeau 10 |
| 2–7–0 | C | Needs a shift | Gaillarde 3, Giga 8, Pavane 5, 23 and 66 |

**Four cases fit the current frame.** In the Allemanda, E3 can be stopped at fret 4 on the C string between two open Cs or between an open C and D. In the Sarabanda, a player can retain finger 2 on D under finger 4 on E, releasing both for C♯ at fret 1. All four preserve target frequency. Events 18, 71 and 68 have both recordings at the requested middle layer. Sarabanda 51 requests the soft layer. The E-string source at the middle layer was marked mp and the C-string source mf. In the bank these takes settle at 400 and 180 ms and their measured decays last 1,030 and 140 ms respectively. The difference involves more than fingering.

**Eight more fit only after preparing a higher position.** In Siciliana 47, the G3–A3–G3 on the E string would admit fingers 2–4–2 with the lower stop retained if the hand already covered frets 2–5. The current fingering rule assigns the two outside notes in first position. It would shift twice and add 55.22 ms to the local hand estimate. In the four C-string 0–5–2 cases the alternative F3 also moves by 13.686 cents.

**Seven require a shift within the triple.** For example, Giga 8 would take D3–G3–C3 at frets 2–7–0 on C. No single four-fret frame spans 2 and 7. The extra transfer estimate is 66.53 ms even though both G3 positions have recordings at the requested middle layer and the same target pitch.

## What happens to the next attack?

For each of these 19 cases, recover the incoming bow direction, speed, position, retained hand position and available idle time from the native trace. Replay the center and the following note with the [bow scheduler](viol_gesture.py). Check that the original delays, note ends and dynamic requests reproduce before trying the alternative. Only the center position changes. The model assigns fingers independently per grip, so prepositioning or deliberately holding a hidden finger is a proposed technique, outside the measurement.

| Center | Original center delay | Alternative center delay | Original next delay | Alternative next delay |
| --- | --- | --- | --- | --- |
| Allemanda 18, 71 | 0 | 0 | 0 | 0 |
| Sarabanda 51, 68 | 3.806 | 3.806 | 16.000 | 4.390 |
| Siciliana 47 | 3.881 | 11.571 | 16.000 | 11.720 |
| Sarabanda 43 | 16.000 | 23.690 | 16.000 | 12.486 |
| Giga 8 | 0 | 5.163 | 0 | 0 |
| Pavane 5, 23, 66 | 3.806 | 50.165 | 3.881 | 4.119 |

Delays are milliseconds after the scheduled bass onset. The other nine centers and their following notes have zero delay in both readings. Eliminating a crossing can leave timing unchanged when the gap was sufficient, and can cost time when a shift replaces it. The Sarabanda pair provides the clearest first-position opportunity. The following C♯ arrives 11.61 ms closer to its intended start. The Pavane cases provide useful controls against always avoiding string changes.

## Rerun

From the checkout root, use the local R106 player, sibling site and installed [Orchidea bank](viol_bank.md). The audit disables the later course response inside its own process to reproduce the matched-head baseline. It reads the native projection and calls the JavaScript sample selector and frequency calculation through Node. It starts no server, edits no checkpoint and writes JSON to standard output.

```sh
.venv/bin/python -IB pretrain/instrument_practice/position_audit.py
.venv/bin/python -IB pretrain/instrument_practice/position_audit.py --details
```

The default includes totals, every pitch tuple, each piece and all 19 excursions. The detailed form adds one row per projected grip. Use `--seed` to vary the default 71102. The bank manifest SHA-256 for this audit was `417c36d87bfb3f30a114fe7fe45f3109145c10e617d2755938e636813550ae4b`. No acoustic preference, player comfort or improvement in phrasing follows from the counts alone.

## Revised catalogue at seed 71102

Run `.venv/bin/python -IB pretrain/instrument_practice/position_audit.py --details` from the checkout. Without the optional return policy there are now 1,032 singles and 193 double stops. Of these 878 singles and 108 double stops admit another grip for the same pitches. Both hand rankings favor fewer total frets for all 986 choices. The bank supplies identified ordinary alternatives for both grips in 640 cases.

The 1,620 baseline attacks comprise 1,176 direct string matches, 394 strokes without a known source course, and 50 strokes taken from another course. Only 819 match both the requested layer and observed string. These are baseline counts. The [responding reading](RETURN.md) uses 1,617 attacks and includes sul tasto. Its live organ and keyboard controls are separate.
