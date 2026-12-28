# An upper note and the time for two steps

**Hold the fit outside playback.** The two-stage predictor won the comparison on one group of seven Couperin preludes, then lost on all four concert groups. The estimate was far too low for the solo recordings and too high for the two reserved continuo works. A useful observation survived the failed transfer. The rapid neighboring-key patterns detected in an existing harpsichord archive were much more frequent at written trills, mordents or turns.

[Plan before fitting](span_plan.md) · [Selection](span_data.py) · [Fitter and diagnostic](span_fit.py) · [Weights, forecasts, coverage and movement results](span_result.json)

## What the distinction buys

A harpsichordist can intend a turn but have too little time before a voice must enter. A larger written value might encourage that intention even at the same projected duration. The candidate model separates those questions. It multiplies a logistic estimate from notation, pulse, meter and known title type by the chance that two waiting times will fit in the estimated seconds. The waiting times are exponential with mean 125 ms each by hypothesis. The completion term is a smooth estimate. It cannot relax fingering, landing or minimum-time requirements.

For a downbeat in common time at a fixed 600 ms, half, one and two written quarters predict 0.43%, 0.54% and 0.67%. At a fixed written quarter, 300, 600 and 1200 ms give 0.39%, 0.54% and 0.56%. The first increase was learned. The second is imposed by the completion term. The unconstrained joint logistic rival learned a **negative** clock coefficient. A positive intervention response alone does not establish the user's hypothesis.

## What was measured

* **Print.** Train on 6,670 eligible voice-one attacks in 39 movements from Concerts 5–10. The edition gives 992 marks in the three specified classes. A grace alone is outside this definition. Match single attacks with a clear written end adjacent to the next note, no ties at the host and no nearby entry in another upper part. The other parts can still interfere.
* **Continuo performance.** Adjust to actual upper key contacts over one figure in ACoRD 001–003. Each retained arrival needs a key within 120 ms of the bass. Use the highest key of its initial 40 ms group. The host is the written bass span in quarters. There were 4,414 eligible arrivals, with only 15, 0 and 3 qualifying returns respectively. The analysis discards absent arrivals rather than treating them as decisions taken on a sounding note. A spread or delayed entry can move a note outside this screen.
* **Acoustic comparison.** Use only cached V14 and V15 pitch-peak tables for external observations. Align the principal top line in each work twice with the [existing monotone aligner](../microrhythm/french.py). The stronger pass requires a strength of at least .50. Both passes must agree within 15 ms at each boundary. The integer reference pitch for the concerts is selected by alignment coverage alone among shifts −1, 0 and −2 from the A440 peak grid. A folded repeat can align to different statements. The host is now the **written upper note** in a fully specified solo part. The shift in musical task from a bass opportunity to a treble host is a substantial transfer risk.
* **Detection.** Within ±3 semitones the next two contacts after the host must be a semitone or tone away, then the host again. Gaps are 50–240 ms each, at most 370 ms combined, with 40 ms left before the next anchor. Require 40 ms of key duration in MIDI. For acoustic contacts use the old [prominence filter](../microrhythm/ornament_scan.py) instead of an inferred release. The control at three or four semitones can itself be musical, so it cannot estimate a false-positive rate. The test misses graces before the anchor and a complete trill whose last root aligns with the score.
* **Time.** The model gets a median of four earlier qualified intervals, initialized at 750 ms per quarter. The current measured length never enters the predictor. The acoustic evaluation uses both endpoints and retrospective alignment to choose eligible examples. Its tempo filter retains 0.25–2.6 s per quarter within a factor of 2.5 of the prior estimate. Offline alignment has access to the rest of the pitch sequence. The results cannot establish online tracking precision.
* **Prior and fitting.** Each of the six source concert books, then each of three training MIDI works, has equal weight in its own stage. The fitted logistic component gets a downbeat flag, pulse flag, compound flag, title indicators and log written duration. Title indicators for prelude, air, sarabande and sicilienne are absent in the MIDI adaptation and retain their pretrained effects. The report stores alternatives with log projected seconds, constant choice, just the two-gap curve, shuffled adaptation labels, scratch and omitted context.

## Selection and diagnostic

Of 5,483 candidate first-voice attacks in 31 primary recorded movements, 4,785 passed the notation screen. A further 1,435 failed anchor checks and 536 failed tempo checks. The remaining 2,814 observations cover 29 movements. The Menuet en trio in Concert 1 and Sarabande in Concert 4 had no agreeing anchors across the two passes. The Gigue and Forlane contributed only five and fourteen opportunities. The combined Musette recording was excluded before alignment. The eighth prelude and Concerts 11–14 and Parnasse remained outside the experiment.

| Existing recordings | Rapid returns at specified marks | Rapid returns elsewhere | Wider interval returns overall |
| --- | ---: | ---: | ---: |
| Stith, seven preludes | 18/44 | 9/492 | 0 |
| De Luca, Concert 1 | 11/81 | 2/232 | 0 |
| Concert 2 | 10/128 | 1/464 | 0 |
| Concert 3 | 14/180 | 3/640 | 1 |
| Concert 4 | 6/103 | 4/450 | 1 |
| Primary total | 59/536 | 19/2,278 | 2 |
| Schröter, Prelude 5, separate reading | 2/8 | 2/92 | 0 |

A rapid return occurred in **11.0%** of eligible marked attacks and **0.83%** of the others. Each primary group shows the same direction. This association can reflect longer marked values and the ease of detecting repeated pitches. An apparent return can belong to another voice. The 19 observations elsewhere cannot be counted as spontaneous ornamental additions. The two solo players and five held recording groups are not independent votes per note. Schröter plays the same prelude as Stith and is outside the primary total.

## Transfer

The table compares mean negative log likelihood in nats. The best rival may differ by row. Lower is better. A rival marked “exposure” has a common fitted rate multiplied by the same two-gap curve.

| Held material | Detections | Predicted total | Candidate | Best rival |
| --- | ---: | ---: | ---: | --- |
| ACoRD 004 | 2/1,558 | 6.26 | .011062 | joint .010680 |
| ACoRD 005 | 1/1,957 | 8.96 | .007407 | joint .006684 |
| Stith | 27/536 | 2.70 | .260878 | written .263058 |
| De Luca 1 | 13/313 | 1.07 | .224153 | exposure .224013 |
| De Luca 2 | 11/592 | 1.91 | .103150 | written .102773 |
| De Luca 3 | 17/820 | 2.30 | .115371 | exposure .114282 |
| De Luca 4 | 10/553 | 1.46 | .106021 | constant .101972 |
| Schröter, duplicate work | 4/100 | .40 | .211840 | written .213157 |

Both held MIDI works and the duplicate performance fall below five positives. The candidate beat every rival on only six of the 29 primary recorded movements with coverage. The archive is a diagnostic reused across research, with new alignment and targets. No performance here is a fresh listener judgment. A future test could follow one preselected upper voice in aligned continuo performances and distinguish approach from return, before trying to transfer a solo mark rate. No fitted component enters the player, and no blind review or saved performance changed.

## Sources and reproduction

Run from the checkout root with the existing local study data. These commands require only the earlier derived tables, the archived ACoRD data, their manifest files and project Python. The second command verifies a complete deterministic rerun including on-disk model forecasts.

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/span_fit.py
.venv/bin/python -IB pretrain/instrument_practice/span_fit.py --check
~~~

The coefficients are research adaptations of the DCMLab Couperin data by Hentschel, Rammos, Neuwirth and Rohrmeier ([keyboard studies](https://doi.org/10.5281/zenodo.14984598), [concerts](https://doi.org/10.5281/zenodo.15027239)) and [ACoRD](../../player/SOURCES.md) by Štefunko, Chiruthapudi, Cancino-Chacón and Hajič jr. Retain the source credits and [CC BY-NC-SA 4.0 terms](https://creativecommons.org/licenses/by-nc-sa/4.0/). The [upstream score audit](../../local/work/signs20/README.md) records an additional CC BY-NC 4.0 citation notice. [David Joseph Stith](../../player/corpus14/french/README.md), CC0 1.0, and [Robert Schröter](https://commons.wikimedia.org/wiki/File:Couperin_Cinquieme_Prelude_Ordinaire.ogg), CC BY-SA 3.0, provide the two prelude sources. [Fernando De Luca](https://www.saladelcembalo.org/hpd/a1.php?p=a2020_04), [CC BY 3.0](https://www.saladelcembalo.org/legal.htm), provides the concerts. Only retrospective aggregate measurements from pre-existing peak tables are reported. No new recordings, score rows, event streams or protected audio accompany the fit.
