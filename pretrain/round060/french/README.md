# French harpsichord recordings · Timing of apparent sweeps

**Use the Booth prelude as a listening reference.** At **5.14–6.62 s** the recording has eleven distinct, widely moving attacks, with a median separation of 143 ms. No second performer passed the same strict test of a continuing sweep. There is too little evidence here to give the player a direction-dependent timing rule.

[Initial plan](PLAN.md) · [Criteria fixed before opening the held groups](LOCK.md) · [File hashes, source credits and results](results.json) · [Exploratory checks](sensitivity.json)

## Where to listen in the original files

The measurements come from audio analysis without a listener rating. Times are from the start of the local file. The three intervals each have eleven paired attacks and three candidate same-direction runs. All passed a width and skip screen. Only the first meets the strict timing check.

| Recording | Time, s | Duration, s | Median gap, ms (middle half) | Early / middle / late median, ms | Up / down median, ms | Older sound persists |
|---|---:|---:|---:|---:|---:|---:|
| Colin Booth, Louis Couperin, [Prélude à l’imitation de Mr Froberger](https://magnatune.com/artists/albums/cbooth-louiscouperin/), track 17 | 5.138–6.620 | 1.482 | 143 (133–169) | 153 / 132 / 166 | 129 / 156 | 6 of 6 assessable |
| Richard Siegel, Rameau, [Musette](https://imslp.org/wiki/Suite_in_E_minor_%28Rameau%2C_Jean-Philippe%29), 553611 | 116.019–117.555 | 1.536 | 175 (108–194) | 92 / 160 / 194 | 162 / 175 | 5 of 8 |
| Richard Siegel, Rameau, [Tambourin](https://imslp.org/wiki/Suite_in_E_minor_%28Rameau%2C_Jean-Philippe%29), 553612 | 52.743–53.859 | 1.116 | 110 (100–124) | 111 / 106 / 114 | 104 / 114 | 9 of 10 |

* The Booth excerpt spans about 14 semitones, with eight skips of three semitones or more. Its surrounding 4.43–6.80 s passage has four unmatched broadband transients. Each Rameau excerpt has one extra transient. We kept both Rameau excerpts outside the strict group. The Musette appears to slow down. The Tambourin stays close to the same pace.
* Steve Wiberg's [d’Anglebert Prélude](https://imslp.org/wiki/Pieces_de_Clavessin_%28Anglebert%2C_Jean-Henri_d%27%29), 68080, gave a weak 46.87–48.08 s proposal. Only four of the eight harmonic peaks have a broadband match within 18 ms. The gigue, 68082, has a tentative nine-strike passage at 69.86–70.65 s with a 77 ms median, one additional transient and uneven grouping. It does not establish a sustained fast roll.
* “Older sound persists” requires two distinct rising spectral peaks of the earlier attack to remain in a 36 ms window beginning 13 ms after its successor. Exclude partials within 70 Hz of the successor’s predicted harmonics. Compare with the previous noise floor, earlier peak and nearby frequencies. Other voices, sample tails, damping and room decay can all contribute. No key-up time, particular hand or succession of harmonies can be identified from this measure.

## How much is independently supported?

The 37 local recordings cover about 87.7 minutes. A harmonic rise detector at 5 ms hops supplied dominant pitch and time candidates. A separate untuned flux detector at 2 ms hops looked for attacks in the original sound. Strict runs require a distinct transient within 25 ms of each harmonic event, median mismatch at most 12 ms and no additional interior transient more than 30 ms from an event. Keep the longest nonoverlapping qualifying runs. Detection can mistake an octave partial or second voice for the main pitch. Absolute milliseconds are estimates. The two clocks' median absolute differences in **gaps** were 9 ms in Booth and 6 ms in both Siegel passages.

| Group | Tracks | Maximal candidates | Tentative maximal windows | Strict runs | Matches ≤25 ms | Shifted timing |
|---|---:|---:|---:|---:|---:|---:|
| Development, Wiberg and Booth | 10 | 26 | 5 | 1 | 202/258 (78.3%) | 40.2% |
| Held, Siegel and Fernando De Luca | 27 | 18 | 2 | 0 | 141/175 (80.6%) | 40.3% |

Timing controls use all maximal candidates away from clip edges, shifting by ±0.35, ±0.73 and ±1.21 seconds. The agreement above displaced times supports real attacks, with no proof of pitch, harmony or playing technique. The stricter harmonic threshold removed every qualifying passage. A post hoc narrower frequency band still found all eleven Booth attacks with no extra, and the Tambourin's extra transient disappeared. Discovery and held performers were separate for this study. Prior projects had used their recordings for other questions.

The predeclared test of the Booth profile has **zero eligible held runs**. As an exploratory check only, phase and direction each slightly lowered absolute log-gap error on the excluded Musette, and both worsened the excluded Tambourin. These two contrasts share a musician. The comparison supplies no validated timing profile for inference. The thirds are retrospective summaries of equal-count groups, never live predictors.

## Reproduce locally

The sources are the V15 local IMSLP and Magna catalogues. Booth is credited CC BY-NC-SA 1.0, Wiberg CC BY-NC-SA 3.0, Siegel CC BY-SA 4.0 and Fernando De Luca CC BY 3.0. The original catalogue URLs and SHA256 values are in the [source ledger](results.json). No audio, score, note streams or event timestamps are exported beyond passage boundaries. The V15 scanner omits 35 seconds of spoken-tag risk on Booth's files. We adopted that convention before the held test.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -IB pretrain/round060/french/report.py
.venv/bin/python -IB pretrain/round060/french/sensitivity.py
~~~

The first script checks the input hashes and requires NumPy, ffmpeg, the original local files and the existing licensed V15 harmonic measurements. The second rechecks the three passage measurements and uses the high-frequency part of the broadband spectrum as a sensitivity check. Audio stays in memory.
