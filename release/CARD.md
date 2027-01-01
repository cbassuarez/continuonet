---
library_name: continuonet
license: other
license_name: component-specific-terms
license_link: LICENSE.md
language:
- en
tags:
- symbolic-music
- figured-bass
- music-generation
- numpy
- midi
- reinforcement-learning
---

# ContinuoNet{VERSION} · R{ROUND}

[Play in the browser](https://cbassuarez.com/labs/continuonet/) · [Download the reader and weights](./player.zip) · [Source credits](./SOURCES.md) · [Evaluation](./evaluation.json)

ContinuoNet plays the keyboard part above a figured bass. Write a bass line, add figures where you want particular intervals, and choose a tempo and instrument. The player supplies an upper part, deciding when to strike or release each key, which fingers to use and how a gesture continues into the next harmony.

{DEMO}

Play the same line again with a different seed to hear another reading. A repeated bass gives the player a second kind of choice. It can keep something from the first statement, vary its response, or leave space. The performance record lets you follow these decisions down to individual key contacts.

This research release by Seb Suarez runs locally on CPU in Python or in a browser worker. The model produces symbolic performance data. The web instrument supplies the harpsichord and organ sounds separately.

## What changed in this version

On harpsichord, a finger can stay down as the next two notes of a broken chord enter. This lets the chord ring while the other fingers move. A wider reach or a crossing can take a little more time, which the hand can recover before the next pulse. In some open spaces the right hand can play a short scale instead.

The reader rehearses each change and checks the other keys, their releases and the route into the next figure. If a change fails those checks, the earlier reading stands. The release includes these general playing rules. Personal edits tied to a particular performance, their selection lists and the recordings used in listening studies stay private.

## Packaging update

Version 1.0.1 removes the offline FFmpeg tools, process pool and external training-script loaders from the Python package. The reader loads NumPy arrays with pickle disabled. R183’s weights and playing rules are unchanged. Extract this version into a fresh directory so files removed from the earlier package cannot linger.

## Try a suspension

Download [player.zip](./player.zip) and check its SHA-256 against [SHA256SUMS](./SHA256SUMS). It contains executable Python code and numeric weights. Use Python 3.14 with assertions enabled.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.4.2
python -m zipfile -e player.zip continuonet-r{ROUND}-1.0.1
cd continuonet-r{ROUND}-1.0.1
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

Listen to [the saved organ take](https://cbassuarez.com/labs/continuonet/#k=C&m=4%2F4&n=1&s=426&b=C3*4+%7C+F3*4+%7C+G3%3A4-3*4+%7C+C3*4&i=organ&q=84&p=AQEEALsEzQSVBbwUMAC3BDwMlAFAAJ0EQwCaBD6yASI8JiI7JyE8JqQBPr4BIDwmvgc1JqoEQQPPAkUCtARA0AIiQSUjQyYfQSIjQCYiPiYcQB8dNyCQBT4ArgRDAIwEO8sCygJFyAEhRyIbRRwhQyYXMB6XBjwAkwZAApkGQwKZBg). At 5.80 seconds the bass moves from F to G. The right index finger keeps middle C down, so it becomes a fourth above the new bass. On beat three, the thumb takes B. In [the plain version](https://cbassuarez.com/labs/continuonet/#k=C&m=4%2F4&n=1&s=426&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=organ&q=84&p=AQEEALsEzQThBNcUMAC3BDwMlAFAAJ0EQwCaBD6yASI8JiI7JyE8JqQBPr4BIDwm2QQ1JqoEQQO2BEUCI0MmIUUmI0gmIkUmrAM3sAPdBDsA4QRDBsYEPgfOA0DRAyBBIRtAHCI-JhswIOUGPADhBkAC6QZDA-cG) B sounds as soon as the bass moves. To reproduce it, remove `:4-3` and save the result as `plain.mid`.

For this build the suspension produced **{CONTACTS} contacts** and MIDI SHA-256 `{MIDI}`. Inspect the fingers with `reader.performance(take)["contacts"]`. [The example script](./example.py) checks the archive and reproduces the digest. A call can raise `reader.NoReading` if the player cannot verify a performance.

## How the player learns

A proposed gesture must fit the sounding keys, the other hand and the next move. Several learned components contribute to the proposal. Explicit checks can reject it and keep the earlier reading.

- A conditional pitch model learned to choose the next grip from observed keyboard playing. Its original five-work split trained on three works, selected settings on a fourth and tested on the fifth. A performer can occur in more than one split.
- A 32-unit gated recurrent network reads the history of issued gestures and produces 24 gesture scores. Four small learned corrections affect phrase, strand, gesture and touch choices. The historical REINFORCE trainer compared each of seven rollouts with the mean of the other six on the same score. The reward combined variation form, gesture frequency, gesture pairs at several distances and pacing. The deployed corrections use half the selected update.
- A second recurrent model predicts rhythmic groupings and hand activity. Its training used 19,548 written pulses from 60 work groups and 7,991 performed pulses from three ACoRD works. Performed material had 35% of the training weight. Gradients spanned 24 pulses at a time, with state carried onward. The player can consult eight completed bars and the current prefix. The 8,320-parameter predictor stores signed eight-bit matrix values with floating-point scales and biases.

The archive also contains indexed gestures, calibration data, hand solvers, and timing and voicing rules. The supplied code supports inference. Reproducing every historical fit requires the source datasets and research environment.

## Size and precision

R183 has **30,971 distinct fitted parameters**. The audit counts shared weights once and excludes reference copies, comparison models and fixed padding. The gesture history network has 8,856 parameters, the pulse network has 8,320 and the model that chooses fingerings for turns has 3,422. The other 10,373 cover pitch, voicing, timing, ornaments and memory.

Ordinary playback can draw on **29,109** parameters across both keyboards and all styles. Each performance uses a subset. Optional Python controls use another 600. The remaining 1,262 belong to fitted outputs and coordinates that the reader discards.

| Storage in `player.zip` | Parameters |
| --- | ---: |
| Signed 8-bit quantization codes | 13,128 |
| Binary FP32 | 9,062 |
| Binary FP64 | 2,267 |
| Decimal values in JSON or Python | 6,514 |
| **Total** | **30,971** |

The reader rescales the 8-bit codes for floating-point inference. Decimal text alone does not reveal the training precision. For example, the pulse network stores 8,240 quantized weights and 80 FP32 biases. The four reinforcement adjustments retain all 1,177 coefficients in FP64.

The **2.69 MB** download expands to **11.57 MB**. It includes the Python reader and 9,166 indexed examples containing 29,240 notes. The examples are separate from the parameter count. The browser runtime, instrument samples and demonstration video are separate downloads.

[Reproduce the R183 audit](https://github.com/cbassuarez/continuonet/tree/main/pretrain/release_parameters) · [View the component inventory](https://github.com/cbassuarez/continuonet/blob/main/pretrain/release_parameters/inventory.csv)

## What was tested

**Release checks.** {CHECKS}

**Written harmony.** In an isolated R168 test, correcting 29 unintended sixths in 128 requests left the other 99 MIDI files and all 96 written controls unchanged. We repeated the test on the combined R172 reader against R167. All 29 substitutions were still gone. The timing or notes changed in 34 of the 128 performances and in six of the 96 controls. The written intervals survived, but the upper hand still omitted the fifth over 16 of the 128 unfigured bass notes.

**Prepared fourths.** In 36 new requests on harpsichord and organ the R172 reader kept all 10 previously playable readings, recovered 23 of 26 refusals and still declined three. These exercises targeted one specific difficulty. The result is not an overall success rate.

**Returning to a section.** In 60 tests of an A–B–A form, R167 could recall the attacks in A while starting the return from the hand position at the end of B. Compared with R165, the returning A changed in 33 performances, including ten with timing changes. In a separate comparison within R167, withholding just the remembered attacks changed 32 of 60 returns.

**Rhythm prediction.** On 4,102 pulses from the reserved performance work, the joint pulse predictor scored 1.842 nats of macro log loss. Resetting its memory gave 1.957. A performance-only specialist scored 1.782. Lower is better. This work had already been used in earlier project studies. These results measure prediction on that material, with no independent listener judgment.

{POSTTRAIN}

## Limits

The performance corpus covers few works and players. Hand checks constrain a model of reach and contact. A player at a physical instrument may still choose a different fingering. Style and meter can have little audible effect on some inputs. Learned memory can change a forecast while leaving the final gesture identical.

The lab can retry a refused reading with a different seed. To reproduce a particular result, record the winning seed, score, settings and reader version or save the take. Timings in a shared browser replay are quantized to 5 ms. Independent runs on different numerical runtimes can disagree.

## Sources and terms

{DEMO_CREDITS}The original ContinuoNet code is licensed under [Apache 2.0](./LICENSE-APACHE-2.0.txt). The weights and demonstration performances have separate terms. ContinuoNet claims no ownership of your music. Existing rights in any material you use or reproduce still apply.

The [ACoRD dataset](https://hdl.handle.net/11234/1-5963) by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. supplies aligned continuo performances. Its derived models and demonstrations retain CC BY-NC-SA 4.0. The separate piano-variation models derived from [TAVERN](https://github.com/jcdevaney/TAVERN) by Johanna Devaney, Claire Arthur, Nathaniel Condit-Schultz and Kirsten Nisula retain CC BY-SA 4.0.

See [component terms](./LICENSE.md), [sources and modifications](./SOURCES.md) and the [dance editions](./dance-editions.json) used to study the preceding pulse and bar. The archive includes no raw recordings, private exercise prompts, listener notes or feedback database.
