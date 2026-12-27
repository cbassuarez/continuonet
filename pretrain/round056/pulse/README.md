# Forecasting compound pulses

The R055 listener received the duration of a bar. Its three quarter windows covered a 6/8 bar correctly in elapsed time, but the second and third windows began on the third and fifth eighths. R056 uses the explicit signature for 6/8, 9/8 and 12/8 and clusters actual upper-key attacks in 1,440-tick pulses at 960 ticks per quarter. A held key adds no onset. A short bar restarts observation on the next written downbeat. Ordinary numeric quarter meters retain their old pulse. The score tempo remains in quarters.

[Plan](../PLAN.md) · [Source ledger](inventory.json) · [Extraction](scan.py) · [Fit](fit.py) · [Portable coefficients](pulse56.json) · [Results](results.json)

## Training data

Reuse the [screened R054 split](../../round054/rhythm/README.md) and [R026 edition provenance](../../round026/banks/README.md) for the previously used local PDMX keyboard archive. The 157 editions across 114 catalogue groups carry public-domain or CC0 declarations in that ledger. First-part upper-staff note starts come from the R025 MusicXML timing reader. Exclude malformed and partial measures, repeat boundaries, off-grid onsets, grace notes and tied continuations. Interrupt history at each exclusion or meter change. Include empty pulses. Simultaneous keys count once. Use the same twelve-part onset classification and clustering as the deployed inference code in this research archive. These written attacks supply no fingering or spontaneous continuo labels.

* Simple pretraining uses 15,832 pulses from 67 work groups. Compound adaptation uses 2,667 pulses from 17 groups including 1,116 in 6/8. A group can have movements in both sets.
* Each work gets the same total weight within each stage. The ten-class linear softmax uses 38 inputs, including the previous two pulse classes and the class at the same position one bar back. The second fit penalizes distance from pretraining. Both fits use 160 Adam updates. The exported signed integers use one scale per output class. They are decoded to floating point for inference.
* On return the previous model contributes its difference in logits between the full and recent histories, retaining the existing 40% coefficient. The new forecast replaces its recent component on compound pulses. There is no new dance rule. The grid control runs the original predictor on exactly the same dotted-quarter observations.

## Per-work loss in nats

Lower loss rewards assigning more probability to the observed class. The inherited predictor here also receives correctly grouped history. Scoring different numbers of quarter and dotted-quarter windows as if they were the same examples would bias the comparison.

| Held work | Pulses | Inherited | Common rate | Pretrained | From zero | Shuffled history | Adapted | Stored bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BWV 865 | 84 | 2.304 | 1.902 | 1.787 | 1.544 | 1.699 | 1.520 | 1.520 |
| K 323 | 122 | 1.964 | 1.532 | 1.532 | 1.323 | 1.364 | 1.233 | 1.233 |
| BuxWV 250 group, external | 66 | 1.579 | 1.278 | 1.786 | 1.229 | 1.334 | 1.207 | 1.206 |

The catalogue mean falls from 2.134 to 1.376 before rounding and 1.377 after. Rounding changes none of 272 most probable labels. Leaving each compound training group out of both stages beats pretraining and the common rate on all 17 groups, averaging 1.238 versus 1.700 and 1.644. Held works have prior research exposure. The log loss gain coexists with lower most-likely accuracy than frozen pretraining on both catalogue works. BWV 865 also has worse calibration and Brier score than the frozen fit. No human preference follows.

[The subsequent playback check](../accent/README.md) shows where a good written prediction fails to become an audible pulse.
