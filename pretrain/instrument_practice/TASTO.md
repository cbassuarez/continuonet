# Sul tasto on the bass viol

[Kristina Wolfe’s Orchidea viola da gamba 0.1](https://www.orch-idea.org/datasets/) includes isolated bowed notes labelled *tasto*. The [archive](https://www.orch-idea.org/data/db/Orchidea_VdG_0.1.zip) credits Wolfe, specifies A415 and carries [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These recordings were trimmed, looped, faded at their outer edges and converted to mono 16-bit 44.1 kHz FLAC. Retain this attribution, the source and license links and the description of changes with shared copies.

## Recognizing the stroke

*Sul tasto* moves the bow's contact point towards or over the fingerboard. [Bowling Green State University's performance notes](https://www.bgsu.edu/musical-arts/prospective-students/dma/dma-projects-performances/Gubaidulina-Portrait.html) describe the placement. The ordinary and tasto labels in this bank come from Wolfe's separate `BVdG-ord…` and `BVdG-tasto…` files. The archive gives no contact distance in millimetres. Loudness, a spectral threshold or a slow onset alone cannot identify the stroke.

To check a return by ear, hold pitch, string, layer, duration and sustain level constant. At MIDI 54 on the C string, compare `viol-ordsulC-F3-p.flac` with `viol-tastosulC-F3-p.flac`. Use each recording's own pitch and gain corrections. Give the bow time to settle, then compare onset, sustained colour and release separately. Try MIDI 44 on low D as a counterexample to an expectation of uniform softening. Confirm the actual file selected for a return, since sparse coverage can leave the ordinary recording in use.

For an echo, a fresh bow gives a natural place to change technique. The source strokes supply no recorded travel between contact points during a sustained bow, no slur across notes and no historical instruction that a returning phrase calls for this technique.

## Coverage

The optional bank contains **34 separate strokes on 27 keys**, MIDI 41–55, 57–60 and 62–69. The manifest uses `instrument="viol"`, `technique="tasto"` and the [ordinary bank](viol_bank.md) note fields. Each `notes[str(m)]` contains the available choices for that key. Select by layer and course where known. Array position alone does not identify either one.

| Playback layer | Written source dynamic | Takes | Sustain RMS |
| --- | --- | ---: | ---: |
| p | 23 p, 1 pp | 24 | 0.0635 |
| mf | 10 mp | 10 | 0.0800 |

There are no strong takes in this range. Eighteen strokes have direct string evidence. They comprise four on low D, eight on G, four on C, one on E and one explicitly open A. Their `recordedCourse`, `course`, `fret` and `open` fields follow the source labels and the seven-fret hand model. Sixteen further recordings omit these fields. The source gives no course for them. A request for an exact string can fall back to the ordinary bank when there is no match.

## What the bow changes

Fourteen pairs share the same pitch key, evidenced course and playback layer across the two banks. Seven pairs also share the source dynamic. These are the seven p-against-p comparisons. A negative change in upper-band share means that a smaller fraction of the loop's power sits above 1 kHz.

| MIDI | Course and fret | Ordinary centroid, Hz | Tasto centroid, Hz | Change in upper-band share, dB |
| --- | --- | ---: | ---: | ---: |
| 43 | Low D, 5 | 181.91 | 284.00 | +7.85 |
| 44 | Low D, 6 | 149.28 | 297.64 | +13.60 |
| 46 | G, 3 | 241.01 | 252.35 | −0.31 |
| 52 | C, 4 | 289.47 | 357.12 | −8.84 |
| 53 | C, 5 | 240.84 | 300.76 | −7.29 |
| 54 | C, 6 | 293.00 | 201.98 | −5.52 |
| 57 | A, 0 | 495.26 | 326.57 | −4.62 |

On the C string at fret 6 the spectral centroid drops by 91 Hz and the onset reaches 20% of sustain at 250 ms, compared with 50 ms for the ordinary stroke. On the open A the centroid also drops, but the tasto stroke reaches that threshold sooner, at 50 ms compared with 120 ms. A fixed darkening filter or a fixed attack delay would miss those differences.

Across all 14 pairs the centroid falls in five, with median paired change +28.49 Hz. The upper-band share falls in nine, with median paired change −1.15 dB. For the seven p pairs the respective counts are two and five, with median changes +59.92 Hz and −4.62 dB. The six mf pairs compare ordinary mf with tasto mp. The last pair compares ordinary p with tasto pp. Each comparison involves a single choice of bow stroke per technique. They do not establish a general effect of contact point, direction or pressure.

The centroid uses the ordinary builder's eleven 200 ms body windows before the loop splice, weighted by spectral power from 30 Hz to 9 kHz. The independent upper-band measurement takes eleven evenly spaced 200 ms Hann windows over each decoded sustain loop. It scales frequency bins by the keyboard target divided by the measured root to compare at the same pitch. For each stroke it reports the median of 10 log₁₀ of the power ratio between 1–9 kHz and 30 Hz–9 kHz. The printed differences use unrounded values. Spectral measures do not establish listening preference.

## Build and checks

Start with the [ordinary bank and its local archive directory](viol_bank.md). From the repository root run

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/tasto_bank.py --fetch
.venv/bin/python -IB pretrain/instrument_practice/tasto_bank.py --check
~~~

The builder requests the exact ZIP byte ranges of 59 eligible WAV members and verifies the member names and CRCs. It accepts plain `tasto`, `tastoopen` and specifically labelled `tastosul` strings. It excludes harmonics, `tastopure`, other techniques, files too small to provide one second of PCM, and labels outside the target range after accounting for the library's pitch convention. Only measured frequencies determine final keys. Omit `--fetch` for an offline rebuild. The local output directory is `local/instrument_practice/banks/tasto/`, with unique `viol-tasto*.flac` names and its own `manifest.json`.

The ordinary inspection rejected two takes. Eleven more lay outside the hand model and one failed to supply a stable splice. Four failed the tighter quality gates. Seven alternate takes were omitted in favor of the preferred dynamic, better stability or a known string. All retained takes meet the ordinary inspection and splice criteria plus the following limits.

| Measure | Gate | Observed range |
| --- | ---: | ---: |
| Absolute keyboard correction | ≤55 cents | 0.02–22.22 cents |
| Independent period discrepancy across loop seam | <10 cents | 0.002–2.325 cents |
| Normalized overlap | ≥0.80 | 0.829–0.997 |
| Calibrated peak | <0.80 | 0.117–0.332 |
| Attack | ≤300 ms | 30–250 ms |
| Settling | ≤500 ms | 100–470 ms |

No pitch uses a neighboring key. Every release crosses −20 dB before the recording ends. The median loop lasts 1.65 seconds. The check decodes each FLAC, verifies SHA-256, loop continuity, level, timing and course metadata, and lists every matched pair. An independent local rebuild reproduced all 34 FLACs and the manifest byte for byte. The manifest SHA-256 is `af1ebf1f74a4bd3f2a2ddfa7edf096cfa631a07fa9f78e8389e2fe6337a14d42`. The sealed ordinary manifest remained unchanged.
