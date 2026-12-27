# R024 · Which sounds reach the keys?

**100 recorded sources. No additional independent take found.** All 100 original VCSL CC0 WAVs match both their Git object IDs and the archived source tree. Each corresponding lossless extract decodes to identical stereo PCM at 44.1 kHz. Across 65 project instrument cache paths, 5,918 FLAC entries reduce to 100 distinct declared PCM stream identities. The earlier 21 harpsichord WAVs are all shared. The local catalog lists ten further files within these exact folders. Those entries have no verified matching audio here. No recordings were downloaded, copied to the repository or inferred from training examples.

The [source manifest](../../../player/instrument/samples.json) pins the VCSL tree. [Credits](../../../player/SOURCES.md) describe the instruments and license. There are 25 roots each for English kit harpsichord pluck, key return, and the Renaissance Organ 8′ and 4′ pipes. Each source is a single RR1 take with no selectable velocity layers. This player emits MIDI velocity 80. The organ has its own recorded room and tail for each pipe. The harpsichord's 76,411-byte room response and the shared hall are generated. An optional harpsichord 4′ is derived from the pluck. None of the reference harpsichord readings used it. The installed MP3 roots total 5,433,041 bytes. The lossless cache totals 52,303,462 bytes.

## Demand

The [strokes panel](../strokes/README.md) supplied 96 original R024 controls. A pristine archived player reproduced their hashes and 4,827 actual key depressions across 35 pitches, MIDI 36–84. The keyboard mapping separately passed all 51 keys from 35 through 85 for each rank with no root farther than one semitone. One organ attack can request two pipes. The table counts calls to each source group, separately from physical key depressions.

| Group | Calls | Exact root | Shifted | Distinct recordings used |
| --- | ---: | ---: | ---: | ---: |
| Harpsichord pluck | 2,579 | 1,265 | 1,314 | 24 |
| Key return | 2,579 | 1,288 | 1,291 | 24 |
| Organ 8′ | 2,248 | 1,097 | 1,151 | 24 |
| Organ 4′ | 224 | 118 | 106 | 16 |

The most requested unrecorded keys were 71, 69 and 67 on harpsichord, and 69, 67 and 71 on organ 8′. Those keys merit actual same-key recordings and additional strikes first. There were 543 harpsichord and 339 organ reattacks within 500 ms. Among the harpsichord returns to a key, 264 could technically alternate between two equally distant adjacent recordings. That would transpose different keys. It supplies no independent same-key takes, and timbre, tuning and balance would require separate verification. No remapping was applied.

The pluck sample ends before key-up for 39 contacts. Each still receives its recorded key return. The natural decay may already be effectively silent. Restoring uncapped source duration would recover **zero** of these. Only six would fit the duration of another equally near root at its projected rate, without checking that its residual sound remains useful. For organ, 2,156 of 2,248 8′ calls and 215 of 224 4′ calls scheduled a recorded release. In 101 short cases the site's existing join check used the decay envelope instead. Keys 65 and 64 alone account for 63 of 92 such 8′ cases. Short recorded releases on those keys are a second concrete acquisition priority. These counts are properties of this panel and decoder.

## Moving the key to the left hand

All 13 accepted redistributions were replayed from the same controls and their MIDI hashes verified separately. The score and registration setting stay fixed. On an 8+4 organ reading, the native `acoustics11.registered` adds the 4′ pipe only for right-hand attacks at or beyond `from_event`. Two of eight organ redistributions therefore lose the additional pipe on the moved key. Both are the carry study at event 6, seeds 24932 and 24937. The five harpsichord redistributions preserve the single register. For uniform registration use carry seed 24934 on harpsichord at event 6.

The changing key is F4 (MIDI 65) above F3, tuned to 332 Hz. The 4′ recording adds the octave. There is no dedicated fifth stop. The keyboard's ordinary meantone fifth above F4 is near 496.46 Hz. The third partial of F4 is a twelfth, near 996 Hz.

| Isolated F4 frequency | 8′ + 4′ | 8′ | Change to 8′ |
| --- | ---: | ---: | ---: |
| Fundamental, 332 Hz | −23.61 | −23.60 | +0.001 dB |
| Keyed fifth, 496.46 Hz | −81.92 | −83.26 | −1.333 dB |
| Octave, 664 Hz | −28.45 | −59.16 | −30.708 dB |
| Twelfth, 996 Hz | −35.54 | −35.55 | −0.002 dB |
| Third partial of the added pipe, 1,992 Hz | −54.19 | −66.47 | −12.276 dB |

These are dry stereo partial levels in dB relative to full-scale sinusoidal amplitude from a Hann-window projection 300–1,100 ms after onset. Both installed root-64 MP3s use rate 1.069984 and the map's −0.06 dB adjustment. The calculation interpolates each channel linearly and compares exactly aligned attacks. It isolates register contribution before the shared hall and compressor. The real notes also move earlier by 32.5 and 34.2 ms. Their full-chord balance and listener response remain unmeasured.

## Loading only the samples used

[load24.mjs](load24.mjs) groups note requests by their actual 4′ flag and calls the unchanged keyboard loader. A key needing both ranks at any point gets both. On the six mixed organ readings, the ordinary loader asked for both ranks on every pitch. The candidate removed 30 unused requests, reducing the summed cold sample payload from 11,782,720 to 9,892,498 bytes, **16.04%**. On all 48 organ controls the reduction was 3.41%. Harpsichord demands were unchanged. The harness checked the exact scheduled names against the loaded set on all 96 controls and 13 derivatives. It also checked a late 4′ activation and invalid pitches and flags.

This is an independent test of a loader option. The site and its service worker are unchanged. Warm caches, background prefetch of the full bank, and two successive loader calls can change network and latency outcomes. The test invokes the installed JavaScript keyboard's load, seal, note, pipe and join logic with local FFmpeg decoding at 44.1 kHz and a scheduling sink. It does not execute a browser audio graph or measure transfer time.

## Reproduce

Run the [strokes panel](../strokes/panel.py) first if its ignored rows are missing. With the local licensed archive, the site checkout, FFmpeg and Node 22 available, run the following from this checkout.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -B pretrain/round024/samples/demand.py
node pretrain/round024/samples/schedule.mjs
.venv/bin/python -B pretrain/round024/samples/audit.py
```

`CONTINUONET_SITE` may select the site checkout. [Results](results.json) pin the sources and indicate each declined release, unused loading cost and mapping count in aggregate. The contact rows and scheduler observations stay in ignored `local/round024/samples/`.
