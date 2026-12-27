# Which part moves before a fifth?

**Keep the player's present protections and scoring.** The written parts support learning where movement tends to occur. They give much weaker evidence for how an accompanying keyboard should execute it. The clearest failure came from the two A♭–G readings. The new estimator put **.920** probability of internal movement on G and **.902** on F. The actual player correctly held G, decorated F and let C fall to the written B♮ or B♭. An independent held-key obligation has to outrank either estimate.

[Fixed plan and disclosed additions](PLAN.md) · [Written fits and controls](metrics.json) · [Editorial and recording comparisons](contrasts.json) · [Emitted contacts](emitted.json)

## What was learned

Each proposed upper line has a known departure and goal over two written bass notes. One score counts activity strictly between those boundaries. Five further scores describe the shape, position, unfolding and last step when there is movement. A pairwise decision asks which of two simultaneous parts moves, given that exactly one does. A direct line, including a held note, is an explicit alternative. The approach uses written endpoints as a proxy for a committed plan. In a historical score those endpoints can already reflect a composer's ornament choice. A predicted turn describes contour only.

The S01 split supplies 121,275 continuous lines for fitting from 247 work groups and 428 score files. There were 28,762 active lines and 21,077 discordant pairs. Calibration uses 27,615 other lines in 64 development groups. The 64 test groups, 39 CRIM masses and original score splits were studied before. The additional transfer material contributes **42 work groups**, 12 sonatas in Corelli Op. 4 and 30 Schütz pieces in Op. 9, yielding 10,780 lines in 78 score files. This raises the 414 groups in the S01 plus CRIM comparison to 456, about 1.10×. These are more evaluation sources for this task. No new work entered the fit. Group identities follow the source ledgers and do not guarantee independence of borrowed material. The audit retained one skipped movement in each additional collection and seven omitted upper parts with unmatched ties in Schütz. Some processed movements supplied no qualifying windows.

Seven small ridge logistic predictors use 28 inputs, including an intercept. The pair uses feature differences. The inputs cover clock, bass motion, register and distances to both harmonies. Calibration rescales logits on development with a positive slope, preserving swap symmetry for pairs. Source and work names, editorial function, actual tie status, inner attacks and observed performance timings are absent. Negative controls omit the destination, use only the clock or shuffle targets within a training work. Maximum finite-difference gradient error per training example was below 2 × 10⁻¹¹. Repeating fitting reproduced the saved weights exactly. The portable inference code was compared directly with matrix scores from disk.

| Written decision | Test positions | Test clock → fit | Op. 4 clock → fit | Op. 4 calibration error | Passed planned gate |
|---|---:|---:|---:|---:|---|
| Any internal attack | 23,953 | .444 → .354 | .463 → .420 | .051 | Yes |
| Which part moves | 4,040 | .693 → .452 | .693 → .549 | .064 | Yes |
| Direction reverses | 5,385 | .635 → .412 | .808 → .702 | .207 | No |
| First internal attack in latter half | 5,385 | .448 → .415 | .366 → .396 | .080 | No |
| Multiple internal attacks | 5,385 | .512 → .446 | .412 → .465 | .139 | No |
| Last grid interval shortens | 1,525 | .218 → .201 | .325 → .371 | .076 | No |
| Arrival reattacked by step | 5,385 | .587 → .497 | .724 → .692 | .171 | No |

Loss is binary cross-entropy in nats averaged equally across works. Lower is better. Calibration error is the work-weighted absolute probability discrepancy in ten equal bins. The numeric gate required lower loss than prior, clock and shuffle in both test and Op. 4, calibration error at most .10 in both, at least 30 examples of each outcome and three informative works in each. Only 17 of 181 multi-attack examples contract in Op. 4. Poor transfer and weak support both matter. The Schütz check is a substantial reversal. Activity loss rises from .664 with the clock to .680 with the fit. The work-balanced observed rate is .428 against .280 predicted. On the same material the reversal score improves from .705 to .567.

**The stronger incumbent matters.** The existing R022 score predicts activity with loss .298 on test, .430 on Op. 4 and .602 on Schütz. On the S01 test, the new estimate beat the clock in 62 of 64 works but R022 in only 12. A supplementary comparison conditioned two R022 marginal probabilities on one active part under an independence assumption. Its loss was .332, .501 and .518 on the same sets, compared with .452, .549 and .642 for the dedicated pair predictor. The incumbent comparison beat the dedicated pair in aggregate on every split. The dedicated fit beat it in only 7 of 52 test groups with available pairs and 4 of 12 Op. 4 sonatas. This comparison was added after the first fit, before examining the incumbent's pair losses. The original gate and coefficients are unchanged. Neither approach distinguishes an indispensable tie from an equal-pitch voice free to turn.

## Is the fifth more florid?

The earlier [Corelli comparison](../../specials/divisions/contrast/README.md) matched editorial HC with home PAC or IAC in the same movement. Here Op. 4 adds a third set. Count new attacks strictly inside a written quarter, average the continuous parts at each position, then average within a movement and give each paired sonata the same weight. A duration match uses only shared preceding bass lengths. The falling-semitone comparison restricts the approach on the HC side. Every value below subtracts the home-close rate. The intervals come from 3,000 whole-sonata resamples and are unadjusted for multiple comparisons.

| Stratum | Op. 1 | Op. 3 | Op. 4 | Op. 4 interval |
|---|---:|---:|---:|---|
| Final quarter | +.146 | +.238 | +.164 | [−.104, +.457] |
| Equal preceding duration | +.144 | +.134 | +.222 | [−.083, +.556] |
| Descending diatonic semitone | +.133 | +.127 | +.130 | [−.097, +.408] |
| First violin | +.061 | +.478 | +.285 | [−.014, +.583] |
| Second violin | +.220 | +.122 | +.043 | [−.249, +.388] |
| Fraction of parts with two or more attacks | +.051 | +.107 | −.006 | [−.019, 0] |
| Preceding two quarters, per quarter | +.045 | +.044 | +.151 | [−.134, +.417] |
| First quarter on arrival | −.133 | +.094 | +.037 | [0, +.093] |

The three point estimates for descending semitones line up unusually well. Only the Op. 3 interval excludes zero. Op. 4 has 22 paired half closes against 28 tonic closes in nine sonatas for this subset. Three sonatas favor HC, three tie and three favor the tonic. **No conditioned increase passed the replication rule.** An exploratory check in Op. 4 gives +.026 on parts already sounding at the start of the quarter and +.281 on freshly attacked parts. Both intervals include zero. A boundary tie alone does not establish a prepared dissonance.

The aligned tables contain 130 HC labels, all major. Local authentic arrivals on the global fifth include 22, 18 and 14 minor examples respectively. Keep their separate editorial meaning. In the paired subset the final-quarter differences against home closes for these minor local goals were +.018, +.024 and −.090. On arrival they were +.156, +.125 and +.042 with six, six and four matched works. These results give no basis for changing the third or training a special minor HC intensity.

## What musicians actually played

The separate ACoRD detector found 129 mobile spans among 14,752 aligned single-figure opportunities across five compositions and 175 takes. The 129 hits occupy 91 of 457 written sites and involve six players. First detected families comprised 102 single approaches, 14 returns, seven doubles and six shakes. Median onset was .145 of an aligned span after the bass. An early approach can have a negative offset. Only 33 hits began in the second half. In rising quarter-note spans 48 of 2,283 matched, against 24 of 2,529 falling quarter-note spans. Unequal players and repertoire can explain this. These are the reused [placement screens](../../round023/practice/README.md). The recorded keys do not tell us which guide voice a person intended.

The stricter [alternation detector](../../specials/divisions/performance/README.md) compares two possible fifths with same-take interior tonic controls. In 001 it found zero versus two hits **before** the bass change, then seven versus one **on** arrival, among 35 paired takes. The preceding lengths were half a quarter and one quarter. The seven manual-alignment pairs had zero hits on either side. In 002 neither site gave a strict hit, over 35 paired approaches and 34 paired arrivals. The sites might be local authentic closes. No editorial half-cadence identity was assigned to these performances.

## Reality check at the keys

The [emitted comparison](emitted.py) calls the single R024 player and reads `reader.performance(p)`. The 16 requests repeat the [voice study](../voices/README.md). Fifteen produced checked performances. The D minor organ request again failed the existing coverage floor. The shift, thin and breath tests returned the same reference under the newer held-key guard, explaining all three differences from R023 and leaving 13 distinct MIDI digests. No performance was edited.

Of 438 adjacent rank opportunities, 132 had unsupported bass motion, 17 involved ambiguous rank evidence, 15 used a different anchor and four had a missing endpoint. Among 270 usable paths, 170 included a spread attack at one or both ends. We treat a delayed first guide attack as the anchor, never as an extra division. There were 61 active paths and 39 held throughout. Six gesture-tagged routes had no extra internal attack by this definition. The model predicted a mean .409 activity probability against .226 observed and disagreed with the actual binary outcome 116 times at .5. On the 100 exact-boundary paths the mean was .347 against .320 observed with 43 disagreements. Counting each MIDI digest once gave .391 against .228, 106 disagreements in 250. These diagnostics are dependent and selected. They do not measure preference.

Of 61 active paths, 58 reversed direction and 49 had multiple internal attacks. The conditional means predicted .554 and .336 respectively. The pair predictor disagreed on 51 of 96 eligible pairs. Even on both A♭–G cases, F was preferred to C but lost to the protected G. This failure is a reason to retain the independent hand and suspension guards. The next transferable question is how to compare **only voices available for division**, using observed keyboard gestures with a verified held-key mask. A policy that simply made all half closes busier would miss this distinction.

## Reproduction and credits

The portable diagnostic uses [ornament24.py](ornament24.py) and [weights.json](weights.json). `contexts(a,b,meter)` takes two R024 structure slots and the numeric bar length in quarters. `predict(context)` returns six probabilities, `choose(left,right)` returns the conditional probability of the first part moving and `independent(p,q)` evaluates the supplementary rival. All outputs are diagnostic. No hand, emission or style choice is made here.

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round024/ornament
.venv/bin/python -B "$D/fit.py"
.venv/bin/python -B "$D/evidence.py"
.venv/bin/python -B "$D/emitted.py"
.venv/bin/python -BS "$D/check.py"
```

The first three commands require local archives and the pinned R024 package. The last runs with only saved results and Python's standard library. The [S01 ledger](../../specials/CADENCE-SOURCES.md) credits JRP, SEILS, DCML and CRIM. Additional transfer counts adapt [DCMLab Corelli](https://github.com/DCMLab/corelli/tree/57d37305a31d3ff7e4be298edb1f6d0eb010447d) Op. 4 and [Schütz](https://github.com/DCMLab/kleine_geistliche_konzerte/tree/b3cc43d4ffc9a141b85400ab460aaeb95c29ea4a) Op. 9 from the same pinned archives. Preserve the DCML publication and citation notices in the ledger. ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) is credited in [project sources](../../../player/SOURCES.md). Retain the [noncommercial share-alike terms](../../../player/ACoRD-LICENSE.txt) for the adaptation. No recording, performer label or generated contact contributed to fitting.
