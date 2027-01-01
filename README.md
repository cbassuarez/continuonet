# ContinuoNet

[![Play in the browser](https://img.shields.io/badge/Play-in_the_browser-A42419?style=flat)](https://cbassuarez.com/labs/continuonet/)
[![Hugging Face model, v1.0.1](https://img.shields.io/badge/Hugging_Face-v1.0.1-FFD21E?style=flat&logo=huggingface)](https://huggingface.co/cbassuarez/ContinuoNet)
[![DOI 10.57967/hf/12854](https://img.shields.io/badge/DOI-10.57967%2Fhf%2F12854-266A91?style=flat&logo=doi&logoColor=white)](https://doi.org/10.57967/hf/12854)

ContinuoNet plays figured bass on harpsichord and organ. You write the bass line and use figures to specify intervals above it. The player decides how the other voices move, when to ornament a note and how long each finger stays on its key.

[Run in Python](#run-in-python) · [Research](#research) · [Size and precision](#size-and-precision) · [Citation](#citation) · [Credits](#credits)

<a href="https://huggingface.co/cbassuarez/ContinuoNet/resolve/v1.0.0/passacaglia-r183.mp4">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/passacaglia-still.png">
    <img src="docs/passacaglia.gif" alt="The opening of the fourth organ variation. The upper notes appear above Bach’s bass as the playhead moves across both staves. Watch the full performance with sound." width="100%">
  </picture>
</a>

**[Watch all four variations with sound](https://huggingface.co/cbassuarez/ContinuoNet/resolve/v1.0.0/passacaglia-r183.mp4)** · Organ · 1 min 37 s · [Open the saved take][bach]

Bach wrote the eight-bar bass of the *Passacaglia in C minor*, BWV 582. We added figures, and ContinuoNet improvised the upper parts. The silent preview shows the opening of the fourth variation.

Listen for the low C at **0:45**. The chord above it holds until the bass moves up an octave. At **1:08** the same bass returns, but this time a voice dips from C to G and climbs back before the bass moves.

<details>
<summary>Compare the first bar of all four variations</summary>

[![Four openings over the same low C and its octave, with different upper voices.](docs/passacaglia.svg)][bach]

</details>

## Try a suspension

What changes if you give the player one more instruction? Listen to the third bar of these two organ takes. Both use the same bass line, tempo setting and seed.

| Bass in bar three | What to listen for |
| --- | --- |
| [`G3*4`][plain] | The thumb plays B as soon as the bass reaches G at 5.80 seconds. |
| [`G3:4-3*4`][suspension] | The right index finger holds C across the barline. It forms a fourth above G. The thumb takes B on beat three, at 7.45 seconds. |

The figure `4-3` asks for that resolution. In both examples, `*4` gives the G four quarter-note beats.

## Run in Python

Download **[ContinuoNet 1.0.1 (player.zip)](https://huggingface.co/cbassuarez/ContinuoNet/resolve/7df4f970ac937526037bf1037df9a93b34ed2b46/player.zip?download=true)** from Hugging Face and [verify the R183 checksum](pretrain/round183/README.md#download). The archive contains the Python reader and weights. It runs on CPU without the training data.

Version 1.0.1 removes offline audio utilities and external training-script loaders. The [release notes](pretrain/round183/README.md#packaging-update) document what changed. Use a fresh directory so earlier files cannot linger.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.4.2
python -m zipfile -e player.zip continuonet-r183-1.0.1
cd continuonet-r183-1.0.1
python
```

```python
from pathlib import Path
import reader

take = reader.chains(
    "C3*4 | F3*4 | G3:4-3*4 | C3*4",
    key="C", meter="4/4", instrument="organ", bpm=84, seed=426,
)
midi = reader.verified24(take)
Path("suspension.mid").write_bytes(midi)
```

The example writes **32 key presses** to `suspension.mid`. Open it in a MIDI player. For the plain version, remove `:4-3` and save to `plain.mid`. Change `seed` to hear another reading.

To inspect the fingering, try `reader.performance(take)["contacts"]`. The browser uses quarter-comma meantone with A at 415 Hz. For the same tuning on a compatible instrument, load the [Scala scale](player/instrument/meantone415.scl) and [keyboard mapping](player/instrument/meantone415.kbm).

## Research

A small recurrent network learned keyboard gestures from [ACoRD](player/SOURCES.md#aligned-performance-midi), a collection of recorded continuo performances. At each figure it reads back what the player has already struck. The reader checks possible continuations against the harmony, the keys still held and the reach of the remaining fingers. Even two comfortable chords can be [difficult to connect](player/FINGERING.md). If the search finds no playable reading, it can raise `reader.NoReading`.

The [release checks](pretrain/round183/README.md#verification) compare the notes, their timing and the saved browser playback. The [study index](STUDIES.md) preserves earlier experiments and their original Python instructions.

| Question | Finding |
| --- | --- |
| [Does the player remember A after playing B?](pretrain/round167/README.md) | Removing the record of keys struck in the first A changed 32 of 60 returns in an A–B–A test. |
| [Did reinforcement improve the training score?](pretrain/release_reward/README.md) | The learned adjustment changed 49 of 72 performances. The average score showed no reliable gain. The study did not test listener preference. |
| [Did a smaller download change the music?](pretrain/round175/README.md) | The full and compact readers agreed on all 156 requests across 39 basses, two keyboards and two seeds. |

[Build a release](release/README.md) · [Fingering](player/FINGERING.md) · [Ornament timing](player/TIMING15.md) · [Local listening tools](dev/training/README.md)

## Size and precision

R183 has **30,971 distinct fitted parameters**. The audit counts shared weights once and excludes reference copies, comparison models and fixed padding. The **2.69 MB** download expands to **11.57 MB**. It includes the Python reader and 9,166 indexed examples containing 29,240 notes. The examples are separate from the parameter count.

Ordinary playback can draw on **29,109** parameters across both keyboards and all styles. Each performance uses a subset. Optional Python controls use another 600. The remaining 1,262 belong to fitted outputs and coordinates that the reader discards.

| Storage in `player.zip` | Parameters |
| --- | ---: |
| Signed 8-bit quantization codes | 13,128 |
| Binary FP32 | 9,062 |
| Binary FP64 | 2,267 |
| Decimal values in JSON or Python | 6,514 |
| **Total** | **30,971** |

The reader rescales the 8-bit codes for floating-point inference. Decimal text alone does not reveal the training precision. [Reproduce the audit](pretrain/release_parameters/README.md) or [inspect the counts by component](pretrain/release_parameters/inventory.csv).

## Citation

Sebastian Suarez-Solis (2026). *ContinuoNet* (version 1.0.0, R183). Hugging Face. [https://doi.org/10.57967/hf/12854](https://doi.org/10.57967/hf/12854)

The DOI cites the original release. The [model files](https://huggingface.co/cbassuarez/ContinuoNet/tree/v1.0.0) and [source code](https://github.com/cbassuarez/continuonet/tree/v1.0.0) share the tag `v1.0.0`. See [CITATION.cff](CITATION.cff) for the machine-readable citation.

## Credits

ContinuoNet is a research project by Seb Suarez. The Bach example uses the [BWV 582 ground](player/SOURCES.md#written-keyboard-variations) typeset by Urs Metzger, [Versilian](https://versilian-studios.com/vcsl/) instrument samples and [Bravura](https://github.com/steinbergmedia/bravura) music symbols.

Copyright 2026 Seb Suarez. The original ContinuoNet Python and JavaScript code is licensed under the [Apache License 2.0](LICENSE). This grant covers the code only. Weights, data, editions, demonstrations and third-party materials retain their own terms.

The ACoRD-derived keyboard models and demonstrations carry [CC BY-NC-SA 4.0](player/ACoRD-LICENSE.txt). The separate TAVERN piano models carry [CC BY-SA 4.0](player/studies/repeats/tavern/LICENSE). See [sources, adaptations and terms](player/SOURCES.md) for the full credits.

[plain]: https://cbassuarez.com/labs/continuonet/#k=C&m=4%2F4&n=1&s=426&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=organ&q=84&p=AQEEALsEzQThBNcUMAC3BDwMlAFAAJ0EQwCaBD6yASI8JiI7JyE8JqQBPr4BIDwm2QQ1JqoEQQO2BEUCI0MmIUUmI0gmIkUmrAM3sAPdBDsA4QRDBsYEPgfOA0DRAyBBIRtAHCI-JhswIOUGPADhBkAC6QZDA-cG
[suspension]: https://cbassuarez.com/labs/continuonet/#k=C&m=4%2F4&n=1&s=426&b=C3*4+%7C+F3*4+%7C+G3%3A4-3*4+%7C+C3*4&i=organ&q=84&p=AQEEALsEzQSVBbwUMAC3BDwMlAFAAJ0EQwCaBD6yASI8JiI7JyE8JqQBPr4BIDwmvgc1JqoEQQPPAkUCtARA0AIiQSUjQyYfQSIjQCYiPiYcQB8dNyCQBT4ArgRDAIwEO8sCygJFyAEhRyIbRRwhQyYXMB6XBjwAkwZAApkGQwKZBg
[bach]: https://cbassuarez.com/labs/continuonet/#k=Cm&m=3%2F4&n=4&s=374461&b=C2*2+C3*1+%7C+G3%3An*2+Eb3*1+%7C+F3*2+G3%3An*1+%7C+Ab3*2+F3*1+%7C+G3%3An*2+D3%3A6*1+%7C+Eb3*2+B2%3A6*1+%7C+C3*2+F2*1+%7C+G2%3A4-n*3&f=C2*3&i=organ&q=65&g=passacaille&r=french&e=0.75&c=key&p=AQQ9AOQCxwH5AsQB-gLEAfgCyQH0AsUB6ALHAeoCxAGlBJYDuQH5AsUB7QLHAeICwwHpAsgB6AK5AeMCyAGoBJoDwAHhAsAB5gLIAfgCyQHuAsMB8gLJAYEDugGJBJMDwQH0AsIB8QK7AeECuQHwArMB4gK0Ad0CuwHaBJSSASQA1AI8AKIEPwBLQwCwAT9ZyQNIWYABMLIBxgFDDPgFN7sB5QI7AOgCPgDrAjP5AsIBOgizAT8OrgE1rgHjAkEAYDgH4QI8BN8CRFdXQVtbRF4qQS8wNzC4AT4AuwFHAMQBQ6QBFzgg4QJIAIgBPAXaAj8E9AFEswG5AUFCHT8eWDVcvQE8BroBRALBAUEBwAE3wAHeAkMAtQE7B0g-CNACO06CAkddT0NUZjJmuQE6AJ0EPhGrAUEGpQEzrgHSAj8AJzcF-wFBJCRDMVY_WrQBN1pJL1rFATcFnAQ7AL8BPgC5ATDCAegCPACyATMESTNW-wE_W1Y8Xq4EKVe6ATUCEDgAUjcSEjUTWzg7WTMnEjIUEjATEysUogQyAPUBNwLzATuRAoYCOAIbMgf4ATcWDjgQDTcQEDUTEDcTqAEkrQH-AjMA4QE_D7cEPBPgAjXLASI3KSM4JBg3GRw1IiAwIa4BNwCuATwAsAE3uQHjAj4GqQFDAckBOwVEO1KGAj5fowFEHxdDGBpBHBc_Ih5BIyEzJMQBQwC8AToDuQE1wgHqAkEAhAE4AqYBPAjOAkR_KDgtnAFBAFlEXFQ3W8YBSgCUAT4DsQFDA64BR48BMjgyzQJIAFg8BJgEPwbJAURSUkhVUz4oGz8hIEQPVEEUIkMmHDUfvQFBAB9ECK8BQxgQQRwNQxcVQRotPzEiNyXUAj4A2QJDAFo7AdcCR1tWQ1lLR1FgMmPCAToP3wJDABtGALABQR4NQxAMQQ8QPxIRPhNSM1fSAkMAJj8H3QFEJh9GLVM6WrQBQwDlAkE8Ej8WFz4bHDwjIC8krgE7ALEBPgCxATC5AdsCPwAoPAa5BjceqwJBCCRDLSc_KilDLys_MCc-KCU_Ki8pL8cBNQC6ATgAvwEryAGGBDcD6gMyBJQEO40ChwI12gEhNyIRJBiBAzMC0AQ8AfQDPwHMBDCWA78BOmAWOBkWOhkUPBcUNxfeAj4A0QJDA-0DOw-_AjPPArsBOgFHPE8UPhcUPBUhRhQtOhAdNSDQAjgP8AE8Dy5BD7cCPC38ATiyAVA3WrwBRwDIAT4BuAFDAhNEFhNDGWhBfRY4GfUCPwAVSAATPBXMAjXjAsEBQQMQRACyAUgBrwFDEAxBFE8_ZBE-FRE8FA83FOICPgCyAkcArwFKtwFKR1tbPz4aMh7CAT4ALEEDKUgAFUYdDEgPDUYPEEQTEEYSWzNg6wI6DdQCPwDXAkMGqAQv3wK9ATsFUj4FtgE7WlwwZeoCNwD9AjwKtQY_DdgCKeoCsgE1BKEBOAF1OnYaOBsjKySFBDcA_QMyA_oDO4EC-QEkhQKOAz8B0wQzBfMCPAjCATrOAQ44EQ43EA04EQ46FBI8Fm8wW8ABMwKoAToaDDwUDzoSEzgaGjobHTwiIzco8gI-APQCOwjcAkME_QIz6AK2AToDqgE_D5kBRA8LQxcaRB8iRic_NUTuAkgAXkQHoAJBAYkCTVpQSFZVSlwlQwQVQRdASBwmNyavAUcAuwE-AaYBQwJsQW0aQxsrODDeAkgAUz8DyAI8AsMCRFFXSFqxATWxAa4BRAOtATe2Ae4COwDcAkMOvQE-FPkDRLUBIEMlG0EgDUMWEkQdHTIhqAFGAKsBQwMRQRMOQxANQRB4M33MAj8H2wI3AecGQwDzAUOBAogCL1mpAT4DGDsdFzwbGj4dGD8gET4XIDAlyQI8AMUGPwCoAUOvAVE_WVUpVbkBNRWIATgAiAErpgG2BDICywQ3AM8CO6sCoAI1JSE3JSE4JRU3Hho1Ih03HiA4JRw3JBEkF8oFMATHBTcCxwU8AsYFPwTEBQ
