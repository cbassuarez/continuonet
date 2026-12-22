# Played upper motion at possible fifth-degree closes

**ACoRD 001–003 does not establish that half closes receive more florid decoration.** The performances show several ways to divide an upper line while retaining the written bass. They also show elaborate tonic endings. The two fifth-degree arrivals used here could be local authentic closes. There are no verified half-cadence labels for these examples. No model was fitted.

## Comparing the same takes

Each row is **one written position**. The seven players each recorded five takes of each of three works. Repeated performances of a single arrival give alternatives for that site. The 105 takes represent only three compositions. The comparisons below pair each fifth-degree arrival with a two-quarter downbeat tonic and, separately, the work's final tonic. Work 003 has no corresponding fifth-degree arrival before a rest. The first two works have one each. Both could be tonicized given the incoming B♮–C and C♯ major–F♯ major respectively. In 002, after two quarters' rest, n59 resumes on F♯ with a natural third. This change alone cannot establish a minor dominant half close.

| Work and position | Bass | Strict alternations, takes | Players with a hit | Strikes | Rapid passages, takes |
| --- | --- | ---: | ---: | ---: | ---: |
| 001 m12 n141, fifth before rest | C4 | 7/35 | 3 | 37 | 7/35 |
| 001 m10 n128, interior tonic | F3 | 1/35 | 1 | 6 | 1/35 |
| 001 m16 n159, final tonic | F3 | 3/35 | 3 | 16 | 2/35 |
| 002 m35 n58, fifth before rest | F♯3 | 0/34 | 0 | 0 | 1/34 |
| 002 m53 n92, interior tonic | B2 | 0/34 | 0 | 0 | 0/34 |
| 002 m72 n124, final tonic | B2 | 0/34 | 0 | 0 | 1/34 |

The larger count at C in 001 is mostly about how often an alternation occurs. Among hits, C has 37/7 ≈ 5.29 strikes and the final F has 16/3 ≈ 5.33. Seven paired takes favor C, three favor final F and 25 tie. Restricting to manually aligned bass reverses the direction, with one eight-strike final F against zero C hits in seven pairs. Restricting to similar measured spans (tonic/fifth from 0.8 to 1.25) leaves just one C hit against zero final F hits in ten pairs. In 002 the final tonic lasts four written quarters against two on the fifth. These exploratory comparisons cannot separate phrase function, player choice, register and available time.

## Hearable differences in the played keys

Times below are milliseconds from the aligned bass attack. MIDI note numbers describe observed pitch, without assuming hand, voice identity or enharmonic spelling.

- **001, player 6974, take 3.** Above F3 at n128, B♭4–A4 repeats three times at −7, 220, 303, 380, 435, 516. Above C4 at n141, F4–E4 repeats three times at 304, 387, 453, 507, 563, 662. Take 2 has simple near-simultaneous attacks at both sites. Player 9404 take 1 rolls E4–G4–C5 on C, then plays four B♭4–A4 pairs on final F, at 261, 515, 672, 777, 839, 927, 975, 1051. This last comparison uses manual bass anchors.
- **002 mm25–26, n42–44.** E3 with 7–6 descends to D♯3 with a raised third and then immediately resolves to G♯3. Player 8780 take 5 adds 61–60–61–63–64–61 at 312, 421, 535, 670, 820, 959 over E3. D♯3 arrives at 1182. The same player's manually anchored take 1 adds 61–60–61–64 at 427, 587, 763, 1194. Player 4054 take 2, also manually anchored, plays 68 and 64 just before E3 and 73 at 510. The ornament is on the approach, and the subsequent resolution precludes treating this as a confirmed half close.
- **002 mm34–35, n57–58.** Before F♯3, player 6974 take 2 plays 65–66 three times on C♯4, delaying the last attack to 816. Take 1 uses 68 and 65 at the start. On F♯3 itself, 8780 take 4 plays 66–65–66 at 166, 275, 355. Take 5 descends 68–66–65–63–61 at 516, 661, 799, 925, 1057. The same take ascends 61–63–64–66–68–70–71 over the final B2 at 358, 467, 578, 651, 732, 816, 1010. Player 9404 take 2 rolls and holds 61–66–70 at n58.
- **002 m60 n105.** Player 6974 take 4 repeats 61–63–61–63–61 at 804, 929, 1000, 1064, 1108 on E3. This E3–D♯3 continues a 7–6 sequence down to C♯3. Take 5 has the slower 64–63–61. A semitone alone would misclassify this passage.

## Measurement and provenance

The 10, 12 and 10 written adjacent downward semitones in 001, 002 and 003 contain **zero** descents to the home fifth (C, F♯, D). In the bass span **before** the step, the strict detector found 1/342, 1/376 and 0/341 eligible performances respectively. Both hits came from player 6974. The broader rapid-motion screen found 1, 4 and 0 hits. Counts describe the detector and its window, with no claim of exhaustive ornament recognition.

[Audit script](audit.py) reads only works 001–003 from the verified local archive. It preserves the source keys and excludes every aligned bass index. Manual bass mappings are used when available, otherwise the project aligner supplies them. The analysis requires both anchors for nonfinal notes and a next attack between 115 ms and 6.5 s later. One take lacks a usable pair at n58. Upper attacks must be at least MIDI 60 and at least three semitones above the bass. The observation starts 50 ms early and ends at the earlier of bass release and 50 ms before the next bass. Final notes use bass release. This conservative window misses some continuations and lower voices. Single-track MIDI supplies no hand labels.

Strict counts require a complete two-key alternation of at least four strikes accepted by [the project detector](../../../../player/acord14.py), including timing, release and competing-note checks. A second screen counts at least four successive upper attacks moving one to three semitones with 38–210 ms between attacks. It includes runs, can capture broken chords and can miss alternations with a long opening. The two screens overlap and should never be added. Examples and thresholds are exploratory.

Run from the root with the original archive at `local/work/acord.zip`.

```sh
.venv/bin/python -B pretrain/specials/divisions/performance/audit.py
cmp local/specials/divisions/performance/report.json pretrain/specials/divisions/performance/observations.json
```

[Aggregate evidence](observations.json) records the archive and row hashes, duration restrictions and per-player contrasts. Local `contacts.jsonl` and `examples.json` under `local/specials/divisions/performance/` include the bass anchors and upper contacts as [zero-based onset/pitch-sorted MIDI index, pitch, relative onset ms, duration ms]. The n numbers are score event IDs.

Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), [ACoRD – Aligned Continuo Realization Dataset](https://hdl.handle.net/11234/1-5963), LINDAT/CLARIAH-CZ at Charles University. Derived alignments, timed excerpts and statistics retain [CC BY-NC-SA 4.0](../../../../player/ACoRD-LICENSE.txt). See [project credits](../../../../player/SOURCES.md).
