# R053 scale audit through the R052 seal

**R052 stores 1.57 times the fitted coefficients of R008.** The largest recent addition predicts turn fingering from the other fingers. The installed instrument bank still has 100 recorded samples. A score study did reach 30.5 times the number of possible roll sites, but evidence for choosing a roll remained sparse.

[Per-file counts and hashes](inventory.tsv) · [Counts, held comparisons and source pins](results.json) · [Reproduce](audit.py)

## What the reader stores

| Snapshot | Assets | Numeric cells | Fitted slots | After identical block collapse | Selected lookup cells |
|---|---:|---:|---:|---:|---:|
| R008 Events | 56 | 837,295 | 22,436 | 22,318 | 128,941 |
| Local site player.zip | 59 | 858,301 | 26,677 | 26,559 | 128,941 |
| R025 in the R026 audit | 82 | 871,641 | 30,920 | 30,676 | 131,051 |
| R052 research | 87 | 876,093 | 35,259 | 35,015 | 131,063 |

The local site's 191 ZIP members match the corresponding files in `player/`. Its ZIP is distinct from the R052 research checkpoint. All 56 R008 assets and all 82 R025 assets survive byte for byte in R052. Checks cover the pinned ZIP and every file in its manifest. No remote deployment was checked.

The [R026 schema](../../round026/scale/README.md) counts predictor weights, biases and policy arrays including zeroes, controls and alternative fits. It excludes constants in code. Numeric cells include metadata, observations and unpacked codes counted once. Lookup counts cover specified tables only. R052 separately stores 486 prototype coordinates, 456 normalization statistics and 83 calibration or quantization constants. This census measures storage. The R026 runtime probe measured R025 only.

| Added asset | Fitted slots | Role in R052 |
|---|---:|---|
| R027 state | 432 | Signed recurrent tensors for performed history |
| R033 pulse | 442 | Two dance families with full, history and signed versions for explicit pulse studies |
| R038 rank | 43 | Adjacent-finger route score on an explicit answer |
| R045 hand | 3,422 | 3,360 signed weights and 62 biases for a planned step and return |
| R049 gaps | 0 | Twelve masses and twelve width/share pairs for timing a rise, also used in R052 ordinary playing |

Identical block collapse keys on shape and float64 values. Also collapsing 195 twin byte representations and the 1,177 inherited slots exactly half the corresponding full arrays gives 33,643. Even that count includes competing fits. It cannot measure model degrees of freedom or determine which keys changed.

## Evidence behind the counts

Report each task separately. Sources recur across partitions and studies. Neither the sum of training rows nor a count of random seeds gives an independent work count.

* **Reference banks.** The same 9,166 touch records cover 277 sites in 105 takes. The division, scale and flourish banks retain 3,832, 1,790 and 1,892 entries. Removing 824 reflections and collapsing duplicates across banks gives 2,548 signed contours, or 3,741 when relative rhythm matters. The historical MR09 bank has 65 examples across five books. These banks predate the recent training.
* **Written training.** [R008](../../round026/scale/README.md) counted 255,184 period windows in 712 files and 482 groups. R022 and R024 reuse 121,275 observations across 247 groups. Of 428 files, 381 already appear in R008 training. The [R033 dance fit](../../round033/inventory.json) used 3,642 pulses in 18 files, including just two passacailles and three siciliennes.
* **New notation.** The [R028 ledger](../../round028/growth/README.md) adds 120 retained training files in 75 groups. Upper ornament hosts grew from 111,567 to 159,613 and marked hosts from 1,370 to 2,005. Earlier repertoire did not clear transfer tests. Comparing just MusicXML under the same roll rule, eligible chords grew from 173 to 5,278. Marked chords rose from 14 to 128 in seven earlier and eight additional positive groups. Full preparation lost to shape on held Chopin. These are score studies under their original research terms.
* **Performed observations.** The same five-work ACoRD archive provides 175 takes by seven players. Its 105 training takes yielded 8,308 committed observations for [R027](../../round027/precision/README.md), 5,712 supervised over 196 sites. [R048](../../round048/roll/README.md) found 283 training rises by six players. R052 applied the resulting timing distribution to existing upward attacks in [five of 96 fresh harpsichord readings](../../round052/transfer/README.md). This result concerns timing once a rise exists.
* **Bass restraint.** In the [R047 screen](../../round047/bass/README.md), 55,183 written hosts across 119 groups yielded 3,159 with adequate written space and only two single mordents in one group. The [R031 common split](../../round031/evidence/README.md) had 12 half and 33 home arrivals, only one half arrival by descending semitone, and zero marked basses at arrival or either preceding position. This cannot calibrate a spontaneous bass choice.
* **Generated labels.** [R038](../../round038/learning/README.md) trained on 571 proposed routes with 238 successes. [R045](../../round045/learn/README.md) used 1,736 finger windows on 21 generated designs, then 746 on seven development designs and 421 on six held designs. These measure recovery of solver behavior.

**Capacity limits.** At 247 groups [R022](../../round022/scale/README.md) development loss rose from .3963 to .3991 to .4097 with 923, 9,203 and 92,003 coefficients. At 21 designs [R045](../../round045/scale/README.md) selected 3,422 coefficients over 33,950 on development loss (.5531 versus .5661). The larger model slightly improved mean held loss but won on only three of six designs. A 10× parameter increase lacks support here. Additional independent examples of the intended decision have higher priority.

## Current keyboard coverage

The [R024 sample audit](../../round024/samples/README.md) established VCSL CC0 identities and source PCM equivalence. Current hashes match its 100 MP3s, lossless FLAC bank, generated room, renderer and key map. The two encodings represent the same recordings. Each of harpsichord, release, organ 8′ and organ 4′ has 25 roots, one take and one recorded velocity layer per root. MIDI 36 through 84 by twos are recorded, except release substitutes 59 for 58. Each layer maps 35–85 within one nominal semitone. Tuning corrections still apply to exact roots. Harpsichord 4′ derives from a faster pluck. Organ 4′ uses separate pipes.

Replaying the mapping on [120 ordinary R052 schedules](../../round052/transfer/README.md) gives 8,641 contacts on 24 original designs. The script matches attack, release, pitch and hand against the archived event list and decodes registration before counting the layers. It does not render or judge sound.

| Layer | Calls | At own root | Neighbor | Pitches used | Roots used |
|---|---:|---:|---:|---:|---:|
| Harpsichord | 7,013 | 3,522 | 3,491 | 45 | 25 |
| Release | 7,013 | 3,487 | 3,526 | 45 | 25 |
| Organ 8′ | 1,628 | 783 | 845 | 45 | 25 |
| Organ 4′ | 108 | 47 | 61 | 22 | 15 |

All contacts fell within MIDI 36–84. Count the primary pluck or pipe once per contact. Of 4,336 calls to neighboring roots, 1,229 were MIDI 67 and 69. Prioritize those pitches for a matched comparison if independent takes become available. This demand estimate gives four harpsichord readings and one organ reading per design. It cannot establish typical usage or an audible defect.

## Reproduce locally

From the repository root, run `.venv/bin/python -IB pretrain/round053/scale/audit.py` with the pinned local archives and sibling site checkout available. Set `CONTINUONET_SITE` to the site repository root if elsewhere. The script rewrites the two reports above and stores pitch counts and sample fingerprints in ignored `local/round053/scale/pitch.json`. It decodes the ZIPs directly and reuses earlier aggregate reports and the filtered edition ledger. It performs no fitting, sampling, network requests or player edits.
