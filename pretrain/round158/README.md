# More than one circuit through a chord

[Plan](PLAN.md) · [transfer design](TRANSFER.md) · [matched results](paired155.json) · [new basses](transfer.json) · [hand and decay](inside.json) · [proof](proof.json)

**Local listening candidate 2efcd9a4511e.** Use the ordinary [long arch](http://127.0.0.1:8843/listen/source-r158-vault), [chaconne](http://127.0.0.1:8843/listen/source-r158-bridge) or [unchanged wave with three strokes](http://127.0.0.1:8843/listen/source-r158-wave). The new course reaches the fingers before the original hand solver. Same site controls, bridge and transport as R152. No public release or change in the chance to start an arpeggiando.

## What the hand can do

In an octave arch I turn back early at one end, traverse the grip and make up the difference at the other. The middle key still sounds on the same attacks. The two exchanges are separated by at least eight strikes. Keep the number of times each pitch sounds, the pitch class on every attack and the total travel bound. A failed whole-hand proof may try one position alone, chosen by the longest span before any sound changes. Other figures use [the original R155 reply](../round155/README.md) and [octave check](../round157/README.md). An earlier build without the isolated retry is local development only.

Development used 144 readings of 12 original exercises with the initial roll draw selected. Of these, 110 played a section, 16 proposed one that fell away, and 18 made no proposal. Count a grip once if its longest literal sequence exceeds three seconds. Test periods three, four and six for at least three periods and twelve strikes, grouping onsets within 60 ms of the first. Figures below are positions, including unchanged ones.

| Gesture | Positions | R152 | R155 | R156 | R157 | R158 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Circle | 58 | 46 | 12 | 10 | 2 | 2 |
| Fan | 45 | 33 | 8 | 8 | 5 | 4 |
| Arch | 55 | 39 | 23 | 12 | 12 | 2 |
| Wave | 55 | 6 | 6 | 6 | 6 | 6 |

The positions column counts grips lasting at least three seconds. Across all lengths, 260 of 605 positions changed in 70 readings, with 24,952 strikes. No onset moved. The same lower keys, outside notes, paired strikes, clocks, hand-offs and endings survived. The 48 separate low-level controls matched. On the exposed long arch, the longest grouped repetition fell from 11.426 to 1.442 seconds. Counting the lead alone gives 54, 38, 50 and six long runs before, three, four, four and six after.

The change leaves room for local repetition. Overlapping exact ABCABC windows on the lead in circles fell from 4,339 to 3,107. Fans gained 105 and arches gained 34. Some arches now rock for five contacts. Across 288 additional artificial doubled grips the ownership of the pitches, the outside six attacks, travel, octave counts and adjacency bounds all survived. The shortest actual octave transition measured 63.05 ms. A successful fingering is evidence of compliance with this solver. It does not establish comfort for a live player.

## Independent exercises and controls

The next ten synthetic basses came after sealing. Counts of long repeated grips below exclude waves. Rows reuse those ten basses across different policies. They are separate assessments of opportunity.

| Draw | Calls | Played sections | Changed readings | Long before | Long after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial draw favors a roll | 120 | 81 | 55 | 148 | 11 |
| Unconditioned | 320 | 29 | 9 | 35 | 3 |
| Named and controls | 60 | 11 | 8 | 21 | 0 |

Severe exceptions remain. The new bank still includes an unchanged 9.677 s arch and 7.494 s fan. The 20 natural waves keep their existing path. In the unconditioned set the affected gesture is uncommon.

Across 364 R106 readings ten MIDI files changed, with the same 72 sections and 19 seams. The 274 R113 examples all played. On 576 style calls only eight changed their hands and notes, from two sets of four. All kept their lower notes, attack positions and tempo. Two of 120 older responses changed only their MIDI digest, with the same two changes in the 158 hand reports. R125's literal MIDI test would reject these intended performances. This verifier checks each field against the earlier packet and explicitly accounts for these differences. In 636 arrival calls the prefix changed five times. The entire measured cadence including its common key remained identical. Return, memory, unwanted triggers, retry and prior closed-hand controls passed. Each new builder also passed the 400-call older suite without bad results and the 185 native and 220 bridge compatibility checks.

## The cost of changing direction

The R064 motion estimate is used at real choices. Replacing its contribution to the new decisions with uniform weights changed 35 of 108 development readings, 62 lines, of which 57 changed under both policies. Limiting context to two recent moves changed 34 readings and 70 lines. These checks establish influence. They give no evidence of listener preference.

On 280 eligible positions the two players delivered 11,200 upper attacks apiece, including 161 additional grouped strikes, and 288 versus 284 octave leaps. The existing rising spread prolonged keys on 867 occasions before and 575 after. Across 960.575 seconds, the third and fifth were both within 12 dB of the strongest member for 305.450 seconds before and 279.900 after. The third spent 16.975 seconds longer below the threshold and the fifth 19.775 seconds longer. This uses sampled dry envelopes and 25 ms centers, with the bass present. There is no inference of perceptual loss. It is a reason to study release in the moving hand.

## Replay

```sh
.venv/bin/python -IB pretrain/round158/verify158.py
```

This reassembles every reader against its parent and checks locally retained evidence. It also corrupts eight independent fields on each of 33 altered grips. All 264 corruptions were refused. Forcing both proposed hand proofs to decline restored R152 MIDI on seven performances. The eighth was the unchanged wave control. The original brush has its own pre-stroke reconstruction before R064 verification.

The [captured Play](fresh.json) and [saved takes](replay.json) each matched all 2,315 contacts including 353 changed keys and nine control brush strikes, within the codec bound for the saved takes. All 594 existing and new routes resolved. The [studio comparisons](sound.json) include local withdrawals of the marked notes from each side. An initial strict PCM comparison failed on the unchanged control. Repeating the same performance through the convolver three times showed a maximum difference of one 16-bit code step. The control has identical attack data and a difference RMS below 0.000001. Each of the seven changed excerpts is above 0.01. WAVs and source packets stay local under `local/round158`. There is no blind vote or production change.
