# Recorded bass viol

The [Orchidea dataset](https://www.orch-idea.org/datasets/) credits Kristina Wolfe and uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [source ZIP](https://www.orch-idea.org/data/db/Orchidea_VdG_0.1.zip) includes the same attribution, license and A415 notice in `licenseandreadme.txt`. The local bank contains recordings of individual bowed notes. The processing trims strokes, blends a sustain loop, fades the outer edges and stores the result as mono 16-bit, 44.1 kHz FLAC. Playback applies level and tuning corrections. Retain the attribution, links and description of the changes with any shared copy.

Run from the repository root with Python 3.14, NumPy, curl and the FLAC command-line tools.

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/viol_bank.py --fetch
.venv/bin/python -IB pretrain/instrument_practice/viol_bank.py --check
~~~

The first command reads the ZIP directory and requests the ranges containing the license and 298 labelled ordinary bass-viol samples. Only those members are retained, with their ZIP integrity checks. Skip `--fetch` to rebuild from the existing local originals in `local/instrument_practice/sources/viol`. The bank and its manifest are under `local/instrument_practice/banks/viol`. Neither directory is tracked in Git. The sealed manifest SHA-256 is `417c36d87bfb3f30a114fe7fe45f3109145c10e617d2755938e636813550ae4b`.

## Pitch, bow and string

The measured partials matter. In the archive an A4-labelled tone measures close to 440 Hz. The G♯4-labelled tones are near the player's A4 at 415 Hz. The builder estimates a common fundamental from up to ten harmonics, then maps measured frequency to the project's quarter-comma meantone keys. It records a fresh estimate on the selected sustain. The player divides the intended frequency by this measured root. A fretted position can have its own target when the six strings share one tied fret.

There are 126 distinct recordings in 132 mappings, covering D2 through A4 (MIDI 38–69). Every pitch has soft, middle and strong options. The first three entries are p, mf and f. Original markings survive in `sourceDynamic`. The bank groups some mp or pp recordings into neighboring dynamic levels. Six strong keys use a neighboring recorded pitch. The largest correction to a keyboard target is 95.49 cents. No other instrument supplies a note.

Course 1 is the highest open D. The other courses are A, E, C, G and low D, matching [the hands](hands.py). The `recordedCourse` field follows an explicit string label or a uniquely matching labelled open string. The `course` and `fret` fields are reserved for direct matches inside the seven-fret model. Of the 126 recordings, 88 have source string evidence and 75 map to a playable labelled position. Eleven pitches have two strings at the middle level, keys 43–45, 52–55, 57–59 and 62. Only the two D recordings bear an explicit open label. The explicitly open G take hit full scale on 245 source samples and was excluded. A clean recording labelled sul G covers its pitch.

For the upper D, compare two mf recordings at the same pitch. On the open D the amplitude crossed 20% of its sustain at 50 ms, pitch settled at 110 ms and the tail reached −20 dB in 490 ms. On the A string at fret 5 those times were 210, 330 and 340 ms. Median spectral power centroids were 1,357 and 822 Hz. This pair shows what the choice of string can change. It cannot separate resonance from the player's bow stroke or establish a general rule about open strings.

## Measured behavior

Times in the manifest are seconds of the source before playback-rate correction. Attack is the first of two consecutive 10 ms windows above 20% of sustain RMS. Settling is the center of the first of two overlapping 120 ms windows with coherent harmonic energy, sufficient amplitude and pitch within 15 cents of the loop root. Decay runs from the release marker until the last crossing of 10% of sustain RMS. The bow pitch spread is the 90th minus 10th percentile in cents across eleven 200 ms body windows. Brightness is their median power-weighted spectral centroid between 30 Hz and 9 kHz. Both measures use the stroke before the sustain splice.

| Recorded set | Takes | Attack, ms | Settle, ms | Decay, ms | Bow spread, cents | Centroid, Hz |
|---|---:|---:|---:|---:|---:|---:|
| Soft | 41 | 60 | 130 | 240 | 6.22 | 316 |
| Middle | 52 | 70 | 180 | 290 | 4.30 | 351 |
| Strong | 33 | 60 | 130 | 210 | 5.12 | 384 |
| Course 1 | 1 | 50 | 110 | 490 | 3.21 | 1,357 |
| Course 2 | 20 | 60 | 120 | 270 | 6.01 | 524 |
| Course 3 | 14 | 70 | 140 | 280 | 5.75 | 361 |
| Course 4 | 13 | 60 | 170 | 240 | 5.25 | 305 |
| Course 5 | 19 | 70 | 150 | 240 | 4.26 | 261 |
| Course 6 | 8 | 60 | 150 | 290 | 4.64 | 154 |

Each row gives medians over distinct retained takes. The course rows use only positions inside the hand model. The pitches and original dynamics differ between groups. The files do not specify bow direction, contact point, string material, hand pressure or a measured sympathetic transfer between courses. A sample of an isolated bow cannot supply a slur transition by itself.

## Splices and checks

The builder separates multiple bow strokes at the valley between them. A 105 ms raised-cosine blend leads from the best matching sustain to the original waveform immediately before the loop start. The natural onset and the final stroke remain available separately. A gain per mapping gives sustain RMS targets of 0.0635, 0.080 and 0.101 before the player master. Median loop length was 1.63 seconds and median normalized overlap correlation was 0.981. The weakest overlap was 0.807. The largest adjusted single-note peak was 0.436. No retained source hit full scale.

The on-disk check decodes each FLAC, checks its digest, exact loop endpoint continuity, body level, course compatibility, timing and an independent autocorrelation period. The period estimate differed from the spectral pitch by a median 0.27 cents and at most 9.36 cents. All release measurements crossed −20 dB before the tail was cut. Those checks cannot establish that the repeating bow texture or the join into release is inaudible.
