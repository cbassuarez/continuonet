# When does the upper part continue across a repeated bass?

In Marcello's two written consecutive bass repetitions, **34 of 61** usable performances of those pairs had an earlier upper key still down across the second bass with no fresh upper attack nearby. Another 21 had both a continuing key and a fresh attack. Six had a fresh attack alone. After a written rest only 8 of 251 same-pitch returns had a continuing key alone. The one Telemann pair had a fresh attack in every usable observation. An upper key can keep sounding through the bass renewal. Counting only simultaneous attacks would miss that distinction.

## What the performers played

These are key events in ACoRD cembalo MIDI. Times are separate medians in milliseconds. The gap runs from the first bass key's release to the next aligned bass attack. Seven of the returns after rests also had an intervening bass attack, so this interval can include playing.

| Written context | Locations | Verified pairs / possible | Onset spacing | First key down | Gap | New upper attack near second bass | Held upper keys without fresh attack |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Telemann, m. 29 | 1 | 33/35 | 745 | 597 | 126 | 33 | 0 |
| Marcello, mm. 2 and 9 | 2 | 61/70 | 730 | 552 | 146 | 27 | 34 |
| Marcello, same pitch after rest | 8 | 251/280 | 1759 | 1207 | 535 | 239 | 8 |

Among pairs with upper attacks at both boundaries, the second group included a key absent from the first in 28/31 Telemann and 10/20 Marcello consecutive pairs. In Marcello seven others dropped keys and three repeated the set. Only the newly attacked keys enter this comparison. A change of keys alone cannot identify a melodic voice or ornament.

Dandrieu has no consecutive same-pitch pair. In single spans leading to **different** written pitches, extra depressions of the original bass occurred in 49/2714 Dandrieu, 10/2613 Telemann and 24/2765 Marcello observations. Those counts include possible ornaments, errors or alignment problems. None of the three pieces supplies a long consecutive repeated-bass chain here.

## Upper activity while the bass key stays down

In Marcello, on written quarters lasting 900–1450 ms between bass attacks, a later upper attack occurred in 132/151 clean spans with multiple written figure groups and 402/671 with zero or one. Median first delays among active spans were 558 and 415 ms, respectively. Five of six players represented in both conditions showed a higher rate with multiple groups. The median paired difference was 12.9 percentage points. Only seven score locations supplied the multiple-group condition. A changed figure gives a musical reason to move, so interpreting this as free embellishment would be unsafe.

In the same duration band with zero or one group, Dandrieu had 50/150 and Telemann 4/40. These sparse contrasts mix different meters, musicians, phrase locations and scores. They provide no general air versus sonata rule. In a future review, check written rests, continuing upper keys and changes of figure separately before judging repeated chords.

## Scope and checks

- Seven players each recorded five takes per work. ACoRD 001 and 003 have written voice parts and 004 a written flauto part. Only cembalo performance MIDI was measured. No singer or recorder timing, hand assignments, audio decay, or player intent is observed. Repeated takes share score locations.
- The archive's bass links were checked for the 21 manually aligned takes. The other 84 use the project's existing estimates. Each counted pair requires both written pitches at the recorded times, key durations at least 25 ms and 0.16–2.5 seconds per written quarter between anchors, including intervening rest time. Missing or implausible links remain unknown. The counts concern verified pairs and cannot estimate how often the written bass was omitted.
- Upper contacts exclude aligned bass notes, last at least 25 ms and are MIDI 48 or higher and at least seven semitones above the bass. The boundary window runs from 80 ms before to 120 ms after an anchor, clipped at the midpoint toward nearby anchors. A carry begins before this 80 ms window and remains down at least 25 ms beyond the anchor. Restricting to more than an octave above the bass still gives 29/61 Marcello consecutive pairs with carry alone. With manual bass alignments only, the primary threshold gives 5/13 consecutive and 1/49 after rests.
- For later upper attacks, exclude spans with another key at or below the bass more than 80 ms inside both endpoints. Count attacks at least 170 ms after the first bass, more than 120 ms before the next and with at least 25 ms of the original bass hold remaining. Group contacts within 45 ms of each group's first attack. Long rolls can pass this filter.
- These are observational measurements only. No listening test, training, rendering, or player change. [Aggregate counts](pedal_contacts.json) include coverage exclusions and threshold checks. Run from the repository root with `.venv/bin/python -B pretrain/instrument_practice/pedal_contacts.py --check`. Omit `--check` to recreate the aggregate from `local/work/acord.zip` and `local/work/aligned.json`.

Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), [ACoRD](https://hdl.handle.net/11234/1-5963). The local archive was unchanged. Derived timing and contact statistics use [CC BY-NC-SA 4.0](../../player/ACoRD-LICENSE.txt). See [project attribution](../../player/SOURCES.md).
