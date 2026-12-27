# R116 · When a hand stays down after the sound has gone

In the archived five-D study, R115 at seed 71111 holds F4, A4 and D5 for most of 20 quarters at 58 bpm. The first three attacks are simultaneous. No new upper key speaks for about 21 seconds. The grip is playable throughout. The three dry samples finish after 7.18, 4.60 and 4.96 seconds.

[Musical question](PLAN.md) · [Sample measurements](decay.json) · [Contact inventory](contacts.json) · [Comparison rules](FIT.md) · [Fit and checks](fit.json)

## What we heard and measured

[decay116.py](decay116.py) decodes the installed harpsichord in memory. All 51 mapped pitches draw on the 25 installed plucks. It measures stereo energy over 100 ms, following the site's exact mapped rate. Relative to each pitch's peak, the last windows at or above −30 dB center on 3.475, 1.650 and 1.450 s respectively. Different rates matter even when two keys use the same sample. The optional octave decays sooner. The hall and release samples are separate. These numbers describe the direct source and say nothing definitive about the listener's threshold. The organ loops.

[contact116.py](contact116.py) recomputes [R059's labels](../round059/contacts/README.md) on all 8,819 previously eligible changed-bass contacts, adds repeated bass sites and filters nine out-of-keyboard observations. The 175 aligned ACoRD takes, seven musicians and five works are already counted elsewhere. One observation sees a common upper key down 150 ms before an aligned bass onset. The outcomes through 160 ms after the bass are a retake, a hold past +90 ms or a release.

| Bass and pitch classes | Written places | Joins | Common keys | Renewed | Held | Released | Entire eligible grip carried with no new upper key |
|---|---:|---:|---:|---:|---:|---:|---:|
| Changed bass | 268 | 5,413 | 8,818 | 2,114 | 5,131 | 1,573 | 1,104 |
| Same bass and set | 18 | 399 | 741 | 185 | 476 | 80 | 204 |
| Same bass and different set | 9 | 250 | 463 | 66 | 371 | 26 | 178 |

The same-bass, same-set cases include only **five joins at three written places** with a candidate four seconds old. None of those five show a partial renewal. The median bass spacing in this slice overall is 468 ms. The central 80% of measured key clearances for its 185 retakes is 65.6 to 134.4 ms. The onset itself tends to be near the bass, often preceding it. That is no invitation to shorten a key the listening player already committed.

## Which common key?

The [conditional study](fit116.py) fixes the number actually renewed and predicts the particular subset. Chance gives every possible equal-size subset the same mass. Training uses 236 changed-bass joins at 65 written sites in works 1–3. The evaluation works and players are reused research checks. The last two columns remove the target player's other works from training as well. Lower log loss is better.

| Predictors | 4 | 5 | 4 without player | 5 without player |
|---|---:|---:|---:|---:|
| Uniform | .957 | .803 | .957 | .803 |
| Register | .866 | .823 | .885 | .859 |
| Elapsed time | .983 | .818 | .991 | .824 |
| Harmony and register | .844 | .758 | .889 | .852 |
| Plus time and hand | .889 | .800 | .975 | .905 |
| Plus matched level and age scales | .857 | .806 | .955 | .898 |
| Wrong pluck map | 1.021 | .904 | 1.146 | 1.054 |

The dry proxy wins over the wrong map. It fails the principal test even though it looks promising on 24 same-set transfer joins (.749 versus 1.073 for uniform). On the other 15 same-bass transfers it loses badly (1.491 versus 1.230). **No fitted coefficients enter the reader.** We can still test a physical response to a depleted sound source under the [next protocol](../round117/PLAN.md).

Run `decay116.py`, `contact116.py`, then `fit116.py` in that order with `.venv/bin/python -IB`. These require the existing local ACoRD alignment, adjacent site checkout and ffmpeg. [Credits](../../player/SOURCES.md). Audio and individual observations stay in memory.
