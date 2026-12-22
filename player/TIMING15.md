# Performer-balanced ornament timing

The acoustic training set contains 2,801 detected two-key alternations from 20 harpsichordists. Of these, 2,590 come from new tracks. Stith’s 211 earlier training gestures now receive 5% of the acoustic weight, as does each other player. Repertoire includes solo keyboard works across several traditions. These are present-day performances of early music. An alternation may be written out or arise from another voice. The detector does not identify a specific historical ornament.

| Source | Players | Tracks | Minutes retained | Gestures | Attacks |
|---|---:|---:|---:|---:|---:|
| [Commons](corpus15/commons/README.md) | 4 | 115 | 287.1 | 407 | 2036 |
| IMSLP | 6 | 69 | 262.2 | 437 | 2210 |
| [Magnatune](corpus15/magna/README.md) | 9 | 505 | 1209.4 | 1746 | 8322 |
| Stith, V14 training only | 1 | 4 | 67.1 | 211 | 1129 |

Measurements store the first onset in seconds, the two alternating key numbers and the successive inter-onset gaps in seconds. Each of 693 files has a different SHA-256. All 13,697 attack times are unique within their tracks. No two tracks with at least two gestures have the same ordered sequence of pitch and gap signatures. There are 2,789 distinct individual signatures. Short gestures with identical pitches and quantized gaps at different onsets remain in the set. See the matching pairs. These checks can miss recut or re-encoded performances.

## Training and sampling

[Training](beats15.py) divides every gap by the gesture mean and fits its deviation from one with the centered [V14 design](beats14.py), using position, parity, length and direction. Ridge penalties are 3 for acoustic and 6 for ACoRD MIDI. Gaps divide a gesture’s weight equally. Gestures divide a player’s weight equally. Total weight remains the number of gestures. The separate MIDI bank has 85 gestures from four ACoRD player codes. Neither bank includes piano.

The supplied school chooses the bank. `couperin` draws from the full acoustic pool across repertoire. `continuo` uses 65% acoustic and 35% ACoRD, a chosen mix. Each draw selects a player uniformly within the bank. Within that player, a difference of one gap in length multiplies selection weight by exp(−1.4) and an opposite initial direction by exp(−0.58). One uniform random draw covers these choices. The sampler resizes the donor’s log residual to the requested length, clips it to ±0.55, scales it by 0.68 and exponentiates it. The resulting factor multiplies the fitted profile. The function returns the resulting mean-one gap curve, the donor median gap in seconds and the source identifier.

## Held-out performance

Each fold removes all acoustic examples by one player, fits the other players and predicts the held-out normalized gaps given gesture length and direction. Pooled gives all gestures equal weight. Balanced gives all players equal total weight. Even predicts one for each gap. V14 uses the earlier Stith-only fit and omits his fold. RMSE averages squared error over gaps within a gesture, then gestures within a player, then players before taking the square root. Lower is better.

| Evaluation | Even | Pooled | Balanced | V14 |
|---|---:|---:|---:|---:|
| 20 players | 0.360907 | 0.284298 | 0.284225 | — |
| All gestures weighted equally | 0.370384 | 0.283147 | 0.283299 | — |
| 19 players outside V14 training | 0.360311 | 0.284539 | 0.284435 | 0.292563 |

Balancing improves the average across players by only 0.000073 over pooling and wins 9 of 20 folds. Pooling has slightly lower error when weighting by gesture. Balancing therefore serves to control each performer’s influence. Even spacing outperforms the balanced fit for Goldstein, Siegel and Zhang. On 19 players outside V14 training, the balanced fit lowers error by about 2.8% relative to V14. This tests mean spacing profiles. It does not test absolute tempo, sampled residuals, choice of ornament, playability or perceived style.

| Held-out performer | Tracks | Gestures | Even | Pooled | Balanced | V14 |
|---|---:|---:|---:|---:|---:|---:|
| Colin Booth | 159 | 483 | 0.382581 | 0.284234 | 0.285716 | 0.296685 |
| David Joseph Stith | 4 | 211 | 0.372059 | 0.279687 | 0.280218 | — |
| Elisabetta Guglielmin | 46 | 80 | 0.286466 | 0.267384 | 0.262531 | 0.283436 |
| Fernando De Luca | 50 | 314 | 0.362416 | 0.266295 | 0.269375 | 0.273468 |
| Hanneke van Proosdij | 50 | 149 | 0.521694 | 0.373839 | 0.381309 | 0.351982 |
| Janine Johnson | 65 | 255 | 0.319777 | 0.268210 | 0.263532 | 0.283101 |
| John Gibbons | 21 | 54 | 0.387885 | 0.304551 | 0.305461 | 0.309150 |
| Katherine Roberts Perl | 76 | 163 | 0.389783 | 0.274131 | 0.275593 | 0.277130 |
| Katherine Shao | 15 | 34 | 0.359168 | 0.266008 | 0.264646 | 0.280918 |
| Kathleen McIntosh | 83 | 316 | 0.297891 | 0.277474 | 0.270316 | 0.282825 |
| Martha Goldstein | 10 | 54 | 0.303755 | 0.309324 | 0.305289 | 0.300014 |
| Maryse Carlin | 19 | 218 | 0.432832 | 0.286978 | 0.290679 | 0.286403 |
| Paul Boehnke | 15 | 36 | 0.349582 | 0.274231 | 0.272846 | 0.289750 |
| Richard Siegel | 2 | 17 | 0.258366 | 0.265545 | 0.266096 | 0.269239 |
| Robert Hill | 3 | 26 | 0.295977 | 0.248463 | 0.245996 | 0.271649 |
| Shuwen Zhang | 1 | 19 | 0.192377 | 0.268550 | 0.260172 | 0.293978 |
| Simone Stella | 38 | 219 | 0.327574 | 0.246593 | 0.243713 | 0.269333 |
| Stefano Ligoratti | 9 | 37 | 0.424549 | 0.299182 | 0.302437 | 0.312787 |
| Steve Wiberg | 4 | 24 | 0.391421 | 0.278765 | 0.280398 | 0.297630 |
| Steven Devine | 23 | 92 | 0.422361 | 0.319548 | 0.325866 | 0.316478 |

## Length matters

Of the acoustic examples, 1,428 comprise only four attacks and another 799 have five. There are 574 with at least six and 130 with at least eight. Sixteen players contribute to that longest group. We repeated the held-out comparison by attack count, still training on all lengths in each fold. The reported errors average only eligible new players. Counts and folds include the individual errors.

| Attacks | Examples | Even | V14 | V15 |
|---|---:|---:|---:|---:|
| 4–5 | 2,227 | .3470 | .2945 | .2841 |
| 6–7 | 444 | .3842 | .2939 | .2956 |
| 8 or more | 130 | .3655 | .2341 | .2252 |

V15 improved the average for short and long examples. The middle group got slightly worse. Only one example has more than 16 attacks. Long trills still require extrapolation.

## Rebuild

A repeat fit from saved measurements produced byte-identical model and score files. With seed 550043 and 8,000 draws per school over lengths of 3–11 gaps, both schools used exactly one random number per draw and returned positive mean-one curves of the requested size. All 20 players appeared in both samples. The continuo draw included 2,874 ACoRD gestures (35.9%).

From the player folder with NumPy installed, run `python3 -B beats15.py` to regenerate the [model](models/beats15.json) and scores from saved measurements and `models/beats14.json`. The optional `--collect` step rebuilds the measurements first. It requires the three source indices, V14 measurements, local Commons and IMSLP peak files from `sound14.py` in `corpus14/peaks` and local Magnatune timing files from `scan15.py` in `../times15`. Follow the source indices for recording credits and terms.
