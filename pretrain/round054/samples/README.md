# G4 and A4 in the installed keyboard

**Keep the existing map.** The pinned VCSL catalogue contains no recordings of either requested key in the four matching layers. Every matching one-shot within the keyboard's MIDI 35–85 range is already installed. No files were fetched and the bank is unchanged.

[Plan](PLAN.md) · [Audit](audit.py) · [Measurements](results.json) · [R053 demand](../../round053/scale/README.md) · [VCSL CC0 credits](../../../player/SOURCES.md)

## What is available

The complete local VCSL tree at `c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e` has 4,550 entries. All 100 source WAVs match their Git blob IDs, [sample manifest](../../../player/instrument/samples.json) and catalogue paths. The catalogue calls MIDI 60 C3, so MIDI 67 and 69 are G3 and A3 there. The convention agrees on every installed recording. Across the checked local caches, 5,918 FLAC entries reduce to 100 declared PCM identities. The [earlier audit](../../round024/samples/README.md) verified lossless decoding.

The English Zuckermann kit normal pluck and release each have 28 sources. The Renaissance organ room 8′ and 4′ each have 27. Of these, 25 per layer are installed. The ten unused catalogue entries are MIDI 34, 86 or 88. Six other files bearing the target pitch names belong to a Flemish high stop or an unidentified harpsichord. Neither supplies a matched take.

## How the existing keys sound in a dry pitch test

The R052 panel used G4 and A4 on 1,229 of 8,641 key depressions. The map uses nominal roots 66 and 68, respectively. Because the source library is near A440 and the keyboard is in quarter-comma meantone at A415, the original source frequencies are already close to the target pitches.

| Layer | G4 calls | A4 calls | Raw deviation in cents G4 / A4 | Mapped deviation in cents G4 / A4 |
|---|---:|---:|---:|---:|
| Pluck | 521 | 475 | −7.12 / +0.09 | +0.018 / +0.015 |
| Organ 8′ | 119 | 114 | −6.14 / +0.91 | +0.001 / −0.002 |
| Organ 4′ | 11 | 15 | −7.15 / +1.09 | +0.002 / +0.012 |

The 4′ joins the 8′ on the same contact. The return layer has one call per pluck and no pitch target. The test compares original WAVs with the site's corresponding MP3s at the installed playback rates. Estimate the stereo fundamental in a Hann window from 120 to 1,250 ms at 44.1 kHz, using linear interpolation for rate conversion and the native renderer's estimator. Nominal targets are 371.187 and 415 Hz, doubled on 4′. The dry estimates do not measure browser output, timbral fidelity or listener preference. Independent same-key recordings would permit a timbre and repetition comparison.

Run `.venv/bin/python -IB pretrain/round054/samples/audit.py` from the project root with existing local assets, FFmpeg and the sibling site checkout. The script writes the aggregate report and a private ledger of the ten unused catalogue entries under `local/round054/samples/`.
