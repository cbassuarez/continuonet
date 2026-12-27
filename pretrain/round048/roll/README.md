# R048 · How three rising contacts unfold

**Keep the point forecast out of automatic playing.** The training distribution predicts variation in a requested fresh rising roll on both reserved works. Adding pitch geometry and previous rolls did not reliably improve the timing of an individual performance. The evidence supports a new controlled listening comparison with varied timings. It cannot choose when to roll, validate a fingering or establish a listener preference.

## Evidence

The [timing inventory](inventory.json) independently verified contact IDs, attack times, minimum overlap and bass alignment for all 5,706 R022 groups in ACoRD. Only original local performed MIDI contacts and timing metadata supplied targets. Written duration is a predictor in quarters. For a fresh rise, take three distinct pitches spanning at most an octave from MIDI 48 or three semitones above the bass, whichever is higher. Each adjacent gap is at least 8 ms and the total at least 48 ms. Require 32 ms of common sounding time. All three attacks must occur at or after the bass and within 240 ms, at least 61 ms before the following bass. Also exclude any earlier upper key that was already down before the original 60 ms anticipation window and still down at bass entry. A high previous bass can conservatively count as such a key. This is an upper-contact proxy. Anatomical hands and intentions were not labeled.

| Work | All R022 rises | At or after bass | Fresh rises | Fresh falls | Rise positions | Takes | Players |
|---|---:|---:|---:|---:|---:|---:|---:|
| 001 | 244 | 180 | 114 | 0 | 29 | 26 | 6 |
| 002 | 260 | 235 | 127 | 0 | 60 | 22 | 6 |
| 003 | 157 | 102 | 42 | 0 | 18 | 13 | 3 |
| 004 | 245 | 212 | 92 | 0 | 35 | 20 | 6 |
| 005 | 243 | 211 | 112 | 2 | 47 | 21 | 5 |

There are 175 performances of five works by seven people. Only 283 fresh rises in 61 takes by six people at 107 positions enter training. Works 004 and 005 were used in earlier research. They remain out of fitting here. No additional music enters. The [R025 held-key analysis](../../round025/pairs/README.md) found just six training rises with a continuously held inner voice. That gesture requires a separate timing study. No observed evidence here supports reversing the estimated intervals for descents or extrapolating them to alternating strokes.

The [microrhythm survey](../../microrhythm/SURVEY.md) separates aligned MIDI from acoustic attack estimates. The [placement study](../../microrhythm/PLACEMENT.md) supplies stylistic possibilities. [R022](../../round022/gesture/README.md) used an explicit 160 ms spread with 74 and 86 ms gaps. [R024](../../round024/strokes/README.md) timed its held and alternating strokes editorially. [R025](../../round025/opening/README.md) classified openings and used a fixed 125.261 ms even rise. The [R028 expanded score bank](../../round028/growth/README.md) counted 128 marked training chords. Written signs give no measured attack durations. None supplies extra independent timing examples.

## Absolute error on performed rises

[Plan](PLAN.md) and [full scores](results.json). Equal weight goes to each work, then musician, take and event. Both reserved works are scored independently. The ridge models use the same training-standardized penalty of .20. History includes earlier qualifying rises in the same take only. The targets are total spread in seconds and fraction of the total elapsed before the middle attack.

| Forecast | 004 width ms | 005 width ms | 004 fraction | 005 fraction | 004 mean gap ms | 005 mean gap ms |
|---|---:|---:|---:|---:|---:|---:|
| Editorial 160 ms | 39.68 | 33.54 | .116 | .117 | 23.12 | 22.89 |
| R025 even | 29.12 | 24.54 | .129 | .124 | 19.40 | 19.73 |
| Weighted medians 120.31 ms and .485 | 29.39 | 25.92 | .122 | .120 | 19.29 | 19.30 |
| Duration, preceding pulse and strong beat | 29.42 | 26.06 | .118 | .116 | 19.54 | 19.14 |
| Add current grip and bass distances | 31.54 | 25.24 | .122 | .113 | 20.27 | 18.72 |
| Prior widths and splits alone | 28.03 | 23.95 | .124 | .113 | 19.22 | 18.19 |
| Full | 29.96 | 23.40 | .125 | .108 | 19.88 | 17.62 |
| Full with prior rises hidden | 30.90 | 25.13 | .122 | .114 | 19.95 | 18.82 |
| Labels shuffled within work | 29.72 | 24.68 | .146 | .137 | 20.09 | 21.21 |

The full model fit training widths to 23.79 ms MAE but beat the even baseline on only two musicians in each reserved work. When the current musician was excluded in all training works, width errors were 28.92 and 25.22 ms. The prior-only arm also reversed on 005 with 24.63 ms. Of 004's 92 rises, 52 belonged to a single musician. One other musician contributed only one. These results rely on six and five player groups respectively.

On events with prior rises available, hiding that history increased width error from 27.13 to 29.68 ms on 004 and from 17.22 to 20.35 ms on 005. With at least three previous rises it slightly helped on 004, reducing error from 31.39 to 31.02 ms. Only three musicians qualified per work. The full model on the looser post-bass cohort also failed to beat the even spread on 004. No direction, share, width or interval control was relaxed after seeing these reversals.

## Timing distribution

The portable empirical law stores 12 equally weighted centroids in seconds and first-gap share. Weighted quartiles of total spread are each divided into three groups by split. Centroids range from 71.75 to 168.94 ms. Evaluation uses the continuous ranked probability score for each marginal and energy score on both gap lengths in milliseconds. Lower scores are better. A point forecast gets no credit for dispersion.

| Distribution | Width 004 / 005 | First fraction 004 / 005 | Two-gap energy 004 / 005 |
|---|---|---|---|
| R025 fixed | 29.12 / 24.54 | .129 / .124 | 31.18 / 31.16 |
| Empirical | 19.78 / 18.77 | .096 / .086 | 21.84 / 22.49 |
| Independent cross of learned gap marginals | 19.56 / 18.45 | .094 / .084 | 21.54 / 22.24 |

The empirical 10th–90th percentile spread interval of 72.67–162.34 ms covered 82.6% and 77.6% of observations by weight. Its split interval .331–.648 covered 66.6% and 77.3%. The [performer exclusions](checks.json) retained the energy gain over fixed in all six and all five musician groups, but only zero and one wins over independent gaps. The latter control has 144 possible combinations versus 12. There is no demonstrated advantage to modeling gap dependence. Proper distribution scores do not imply that a single sampled rendition will be closer to an actual roll.

## Portable research interface

Keep [roll48.py](roll48.py) beside [roll48.json](roll48.json). No player is modified. `predict(keys,bass,duration,pulse,strong,history=(),direction="up",held=False,arm="full")` is a diagnostic point estimate. Use written quarters, seconds per quarter from completed preceding intervals, and only prior qualifying `(width_seconds, first_gap_share)` pairs, oldest first. The caller must remove unplayed or incomplete proposals. The earlier R025 observation stores width without the first gap, so its history cannot be passed directly. `distribution()` returns the weighted centroids. `draw(u)` takes a reproducible unit draw. Offsets are relative to the already chosen first attack. A held request or a direction other than up is unsupported. The distribution does not check a score, physical key, timing budget, register or eligibility. Any future caller must verify those independently, including the final contact schedule after substitutions and rejections.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round048/roll
.venv/bin/python -IB "$D/inventory.py"
.venv/bin/python -IB "$D/learn.py"
.venv/bin/python -IB "$D/check.py"
```

Derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), [dataset](https://hdl.handle.net/11234/1-5963). This timing adaptation and fitted weights are under [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt). See [source credits](../../../player/SOURCES.md). No original recordings or performed pitch sequences are redistributed.
