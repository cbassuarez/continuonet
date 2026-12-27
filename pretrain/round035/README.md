# R035 · Prepare the finger one chord earlier

[Open the listening server](http://127.0.0.1:8784/labs/continuonet/) · [Common R034 player](../round034/README.md) · [Plan](PLAN.md) · [Release trial](RELEASE.md) · [Results](receipt.json)

On the [96 recurring-ground requests](panel.json), allowing the hand to plan from the preceding chord raised complete readings from **65 to 82**. Fifteen of the 17 gains came from the same F-minor ground. A cheaper intervention that offered the old lift during chord construction gained nothing. The new planning window is an offline study. Both ports serve the identical R034 archive, with no change to ordinary playing.

On [eight additional bass lines](transfer/README.md), seven improved and one already passed in every condition. Complete readings rose from 66 to 94 of 96. Two of the lines share a transposed bass. The [integrated version](../round036/README.md) tests the same preparation after the ordinary search fails.

## Listen

Start with the organ in the first row. At **3.89 seconds**, both versions hold C5. In the first, listen for a high third about 850 ms later. In the second the third sounds an octave lower, only 49 ms after the bass. The first difference in the turn comes around 2.58 seconds. [Timings on both keyboards](hearing/README.md).

The F-minor bass moves through D♭ with 7, 6 and 3 above it to C in the bass. Listen for a held C while F moves to E natural or E♭ and B♭ moves to G. Follow what happens on each of three statements. The separate F ending stays in place.

| Arrival | Original fingering | Earlier preparation |
|---|---|---|
| Organ, C major | [Ordinary](http://127.0.0.1:8784/listen/prepare-organ-major-base) | [Prepare](http://127.0.0.1:8784/listen/prepare-organ-major-earlier) |
| Organ, C minor | [Ordinary](http://127.0.0.1:8784/listen/prepare-organ-minor-base) | [Prepare](http://127.0.0.1:8784/listen/prepare-organ-minor-earlier) |
| Harpsichord, C major | [Ordinary](http://127.0.0.1:8784/listen/prepare-harpsichord-major-base) | [Prepare](http://127.0.0.1:8784/listen/prepare-harpsichord-major-earlier) |
| Harpsichord, C minor | [Ordinary](http://127.0.0.1:8784/listen/prepare-harpsichord-minor-base) | [Prepare](http://127.0.0.1:8784/listen/prepare-harpsichord-minor-earlier) |

These are the first paired major and minor examples on each instrument in F minor, seed 28001. The final E♭4 attack before the approach is at tick 2712 on harpsichord or 2717 on organ. Its release stays at 2851. **The right hand assigns this note to the thumb instead of finger three.** Every earlier contact sounds at the original time, with no newly omitted ornament positions. Each major example gets one of three joins right before preparation, each minor example zero of three. All four reach three of three with preparation.

The browser plays a verified saved performance. The different finger is recorded in [the assignments](takes.json), and you hear the later choice of voicing and ornament. Many later contacts change. These examples do not establish the effect of switching just one finger in isolation. The [sampler comparison](sound.json) found a peak difference below 0.00000015 ahead of the approach and between .296 and .547 in the following window. There is no listener judgment here. [Direct saved links on 8783](listen.md) also work.

## What counts as correct

On each written arrival, keep the assigned common pitch across the bass attack in the same octave. The third and sixth must resolve in their own ranks by the written steps. Their actual keys must sound for at least one fifth of the respective harmonies. Sound the requested local third without the conflicting inflection at the early check. Keep the root in the bass and verify actual MIDI, releases, chronology, fingers and voice-leading obligations. A reading passes only when every occurrence passes.

The intervention changes when the planner must have settled its choices. The default locks every earlier upper contact and its finger up to the approach. The experiment lets it choose anew from one written slot before the approach, within that statement. It fixes every earlier key, release, transfer and grip before that point, plus all left-hand contacts, bass, clock, registration, seed, figures and instrument. Only the 31 failed complete readings received alternatives. A proposal must satisfy the original guard from its revised boundary. The measurement independently checks the final result. No already played notes are changed.

| Existing test ground | Complete by default | Complete after earlier preparation | Correct joins, before → after |
|---|---:|---:|---:|
| D minor | 23/24 | 23/24 | 47 → 47 |
| F minor | 7/24 | 22/24 | 32 → 69 |
| A minor | 16/24 | 18/24 | 59 → 62 |
| B minor | 19/24 | 19/24 | 41 → 41 |
| All | 65/96 | 82/96 | 179/240 → 219/240 |

The [R028 designs](../round028/frozen.json) have been used in prior development. They represent four grounds. All 17 improved readings have distinct original MIDI. All change the earlier finger records, 12 also change earlier sounding contacts, and there are three additional ornament omissions. Gains were seven on harpsichord and ten on organ, seven at major and ten at minor arrivals. The 14 incomplete readings remain incomplete. Automatic use would need evidence on new grounds, likely cost in musical activity, and a check of the actual cutoff when an earlier phrase has already been sent to the instrument.

## Why the release matters

The [C♯ minor diagnostic](results.json) uses the six earlier requests with ten interrupted joins. The [other two voices](line/README.md) explain why simply holding G♯4 is inadequate. Across those ten joins, the correct arrival third is present at every early check. Yet only two of 20 moving lines meet both the rank and duration tests.

Allowing one preceding chord fixed all eight organ joins across four requests, two distinct schedules. Further lookback gave the same MIDI. Neither harpsichord request passed, even with three earlier chords. In the organ example the preceding A3 lifts at tick 3794 in place of 3797. The three ticks are about two milliseconds. The earlier release is requested by the whole-hand fingering search after the key has been proposed. Offering the exact old contact at construction time [did not help](pilot.json).

The site has no C♯ minor selector. The [raw organ measurement](organ.json) uses exact native times and the site's sampler on 8783. The initial test through 80 ms before the approach **failed**. Peak differences were .00685 and .00259. The pipe renderer begins its transition to the recorded tail as much as 120 ms before key-up. An additional measurement through 200 ms before the approach gave at most .00000033, comparable to repeating the same input. Both windows are retained. Differences during the approach and arrival peaked near .16 and .31. They include the changed preparation and following music.

## Reproduce

Use [R034](../round034/README.md#reproduce), its stress observations and gaps audit, and the 8783 server. The two presentation ports share one model. The last command serves all 151 saved performances.

~~~sh
D=pretrain/round035
player=local/round034/player-8b73aed4d16c
.venv/bin/python -IB "$D/horizon.py"
.venv/bin/python -IB "$D/pilot.py"
.venv/bin/python -IB "$D/panel.py"
.venv/bin/python -IB "$D/examples.py"
node "$D/organ.mjs"
node pretrain/round028/sound.mjs 8783 "$D"
.venv/bin/python -IB "$D/verify.py"
.venv/bin/python -B dev/serve.py --whole --port 8784 --player "$player" --takes local/round035/links.json
~~~

Use `node pretrain/round035/links.mjs` from a second terminal to check every redirect and the archive identity. See [the line study](line/README.md) for its separate replay command.
