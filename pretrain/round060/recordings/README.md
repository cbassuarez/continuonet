# Recorded reference for arpeggiando

[Study plan](PLAN.md) · [Screening rules](LOCK.md) · [First fit](fit.json) · [Independent test plan](REPLICATION.md) · [Replication](replication.json) · [Surrounding passages](context.json) · [Longer windows](density.json)

The most useful transferable signal was the speed of the last few attacks. A direction change by itself did little to tell us how long to wait. The recordings contain quick successive sweeps and much more spacious playing. We use the brisk part of the distribution for the requested rolling texture.

## Where to listen

Times in seconds refer to the project's local files, measured from the start of the decoded audio. The reference pages identify the recordings. No music needs to be downloaded to rerun the study here.

| Recording and local catalogue key | Window | What survived the acoustic checks |
|---|---:|---|
| Stefano Ligoratti, Bach [Chromatic Fantasia](https://imslp.org/wiki/Chromatic_Fantasia_and_Fugue%2C_BWV_903_%28Bach%2C_Johann_Sebastian%29), i15_71668 | 17.714–18.454 | Two movements, eight paired attacks, seven pitch agreements, six usable gaps, median 104 ms |
| Same recording | 129.499–129.919 and 157.209–157.644 | Two separate six-strike movements. Each had five intervals with median 80 ms |
| Same recording | 310.579–311.219 | Two movements. Eight paired strikes, seven agreements and six usable gaps at median 76 ms |
| Stefano Ligoratti, Handel [E-major Prelude](https://imslp.org/wiki/Suite_in_E_major%2C_HWV_430_%28Handel%2C_George_Frideric%29), i15_71639 | 19.069–20.564 | Two movements, 10 of 11 attacks corroborated and eight surviving gaps at median 174 ms |
| Colin Booth, Buxtehude [BuxWV 246, variation 6](https://magnatune.com/artists/albums/cbooth-buxtehudes/), m15_cbooth-buxtehudes_07 | 26.744–27.229 | Two movements, seven paired attacks, five agreements and six gaps at median 81 ms |
| Hanneke van Proosdij, Chambonnières [Sarabande](https://magnatune.com/artists/albums/proosdij-chambon/), m15_proosdij-chambon_03 | 50.679–51.669 | Nine paired attacks, six agreements and eight gaps at median 96 ms |
| Janine Johnson, Pachelbel [Ciacona in D](https://magnatune.com/artists/albums/jjohnson-german/), m15_jjohnson-german_14 | 274.189–274.954 | Eight paired attacks, all eight keys agree, seven gaps at median 110 ms |
| Janine Johnson, Telemann [Passacaille](https://magnatune.com/artists/albums/jjohnson-telemann/), m15_jjohnson-telemann_08 | 147.079–148.909 | Three movements, 13 paired attacks, 12 intervals at median 166 ms |

Only the two Ligoratti performances trained the new predictor. The other examples above are checks on it. This is audio analysis of possible broken-chord movement, including written figures. Neither a momentary leading pitch nor an attack time proves which hand played it, the exact release, a chord boundary or a free improvisation.

## Two measurements of an attack

[measure.py](measure.py) checks the catalogue file hashes. The first clock uses V15's 62 ms harmonic novelty across odd and even partials. The second decodes the local audio again and detects rising broadband energy in 20 ms frames every 2.5 ms. A separate harmonic comb compares the sound before and after those transients. It can estimate lower pitches outside the trill detector. Both observations come from one waveform, so they share acoustic errors.

The movement screen requires four or more successive strikes going one way, covering at least eight semitones with two or more skips and no interval over nine semitones. An isolated movement needs six strikes. A passage can also have two or more consecutive movements. The thresholds select for breadth and miss many shorter grips. They say nothing about their relative frequency in practice. [screen.py](screen.py) removes unmatched or duplicated attacks and gaps containing an additional strong strike. Each retained gap has two corroborated endpoints. A passage with other missing strikes can survive. Historical data, musicians and acquisition credits remain in the [project catalogue](../../../player/SOURCES.md). These are local research measurements. The source terms include CC BY-NC 3.0 on Ligoratti and CC BY-NC-SA 1.0 on the Magnatune performances. No source audio, pitch paths or ordered timing sequences are packaged.

The development screen matched 129 of 146 candidate attacks, compared with 36 or 32 after shifting by 30 ms. It kept 78 intervals from 16 passages, five of them linked movements. Only four usable gaps crossed a direction change. In the larger replication 1,689 of 2,292 attacks matched, against 802 and 731 shifted. Of 738 attacks in retained passages, 675 paired and 534 agreed on the leading pitch. For 243 the competing spectral estimate exceeded 78% of the strongest. Differencing the two clocks gave a median passage-level discrepancy of 6.25 ms. A detection cannot by itself identify a chord or a keyboard technique.

## What transferred

The [fit](fit.py) gives each performance equal weight, then each passage within it, then each surviving interval. It predicts log elapsed time with a ridge penalty on every slope. Its short memory is the mean of up to three earlier log gaps. Training resets after a gap the detectors could not confirm. No generated example entered the fit. The two sets of Stella preludes gave **zero eligible passages**. The shared Handel prelude produced two candidates with only four joint pitch and onset agreements among 15 strikes. FFmpeg reported damaged MP3 headers on the Stella files. The first 110 seconds of the shared prelude decoded without warnings under strict error handling. The [direct alignment](../continuity/HANDEL.md) yielded three consecutive clean gaps from the first candidate and no reliable second match. We kept that failed test. The cross-player check on 137 further recordings had 24 passages on 15 recordings. Mean squared log error fell from .23439 to .19763 using history. Adding reach and turn raised error to .20136. Direction raised it again to .20374.

A [separate locked replication](replicate.py) used the frozen weights, including signed-byte export, with no fitting. Of 505 local Magnatune entries, one had no measured audio after the catalogue's 35-second credit exclusion. 78 recordings by nine performers contributed 106 passages and 489 gaps. Twenty-eight passages had more than one movement. Only 35 gaps coincided with a turn. Use these as repeated observations within a limited set of performers.

| Test | Pooled log MSE | Recent speed log MSE |
|---|---:|---:|
| All, signed byte weights | .26750 | .24482 |
| All, floating weights | .26750 | .24481 |
| Five performers outside companion studies | .26034 | .23820 |
| Four performers included in companion studies | .27222 | .24919 |
| Stricter corroboration | .22838 | .18465 |
| Harmonic clock | .26303 | .24128 |
| Multiple movements | .24185 | .21704 |

The sign held when omitting any one performer. Five performers improved individually. Van Proosdij, Johnson, Carlin and Devine got worse. This gives limited support for pace memory. The fit uses signed-byte coefficients with floating arithmetic. It does not train quantized gradients.

The fast quartile of movement medians was 80 ms in development, 91.9 ms under stricter pairing there, and 80.6 ms in replication. Median within-passage interquartile width in development was 17.2 ms and rose to 41.9 ms under stricter pairing. The replication value was 35.7 ms. The player uses the development values. Speed selection, the projection to keyboard limits and the choice to move between positions are design decisions. There is considerable uncertainty in the width estimate.

## Sustained passages

We examined longer contexts after fitting. [Fourteen recordings](CONTEXT.md) were eligible. One further passage met the relaxed continuity criterion. Johnson's Passacaille at 145.574–149.649 seconds has six movements and 27 candidate strikes, 26 paired and 24 with matching pitch. The 24 usable gaps had median 173.75 ms. The quick single sweeps and this sustained passage occupy different parts of the distribution.

The [descriptive check of two eight-second windows](density.py) selected after inspecting Ligoratti's fantasia found 62 of 66 onset matches at 12–20 s, with median 115 ms over 57 consecutive pairs. At 124–132 s it found 83 of 99 onset matches and 61 matching pitches. The 69 corroborated intervals had median 80 ms, ranging from 80 to 82.5 ms across three thresholds. Those seconds include interleaved attacks. They provide a reference for audible density. We have no evidence of a single hand sweeping one chord freely for seven seconds at that speed. Neither check entered the weights.

## Reproduction

Use the original local project libraries and ffmpeg. Run from the repository root with single-threaded BLAS. Rebuild the first study before the replication. The final density comparison also needs the rendered local wave.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round060/recordings
$Y -B "$D/screen.py"
$Y -IB "$D/fit.py"
$Y -IB "$D/magna.py"
$Y -IB "$D/replicate.py"
$Y -IB "$D/recheck.py"
$Y -IB "$D/context.py"
$Y -IB "$D/density.py"
~~~
