# What the bass tells us about a dance

**Keep the written bass fixed.** In 3/4 the passacailles initially appear to favor a longer downbeat. The prediction fails once repeated patterns count once. Two additional siciliennes turned up inside complete sonatas. A strong 12/8 contrast in stepwise bass motion reverses on both Couperin movements. None of the comparisons establishes how a player should alter bass attack or release.

[New upper transfer check](TRANSFER.md) · [Plan](PLAN.md) · [Aggregate counts and held results](results.json) · [Candidate editions and prior exposure](sources.json)

## Two usable labels inside longer works

The [earlier catalog study](../../round025/dances/README.md) matched titles, subtitles and song names. A second search included tags, spelling variants, work numbers and internal movement headings. The following movement bounds are **zero-based MusicXML measure positions**, including incomplete measures, start inclusive and end exclusive. Verify headings in the first part before slicing the parallel accompaniment.

| PDMX entry | Position | Written source | Bass observation |
|---|---|---|---|
| [1023551](https://musescore.com/user/2157026/scores/1023551), Handel, recorder sonata in F | 74–85 | “III Siciliana” until “IV Allegro”, 12/8 | Part 3, staff 1, Cembalo. Ten eligible downbeats in eleven bars. |
| [897801](https://musescore.com/user/13172/scores/897801), Bach, BWV 1035 | 213–270 | “Sicilliano” until “Allegro assai”, 6/8 | Part 1, staff 2, two-staff edition marked Harp. 52 eligible downbeats in 57 bars. |

The Handel **meter does not change at the next movement**. Inspecting that heading corrected the provisional 74–113 scan before scoring. Its edition appears in the [reentry inventory](../../../player/REENTRY-CREDITS.json) as Public Domain Mark, excluded with zero fitted positions and rows. BWV 1035 has CC0 metadata. Its edition ID has no hit in the 13 checked ledgers. These are two additional movements for the dance study, zero new composers and zero independent performances. Keep them separate for a frozen upper-part evaluation. Bach also supplies the earlier BWV 1031, so withhold both for a composer check. The two harpsichord parts in Handel permit a closer keyboard comparison than pairing the recorder with a keyboard right hand.

Additional candidates have limits.

* The [BuxWV 137 edition](https://musescore.com/user/5199981/scores/5706662) has a Ciacona cue at 74 in 6/4 and contradictory major and minor credits. It appeared in earlier project ledgers. The counts remain quarantined. No additional 3/4 passacaille cleared this search.
* BWV 1004 and BWV 1001 have explicit solo-violin movements in entries 5495876 and 5549919. Other encodings and arrangements of those numbers do not supply new compositions. Telemann's Lilliputsche Chaconne, entry 66851, is for two violins in 3/32. A second violin is a poor proxy for a continuo bass. These movements remain outside the counts. Finger's Ground, entry 6086760, carries both ground-dance tags without an unambiguous heading. The earlier title and meter conflicts remain excluded.
* The local PDMX catalog has 254,077 rows. Of these, 222,820 have both required paths and an accepted catalog license without a conflict. A deliberately broad but nonexhaustive historical composer / title screen selected 1,047 for internal review. All matched the metadata ID and permitted URL without an open dispute. Seventeen failed the inherited XML size or structure checks. 35 returned heading candidates or manual controls. Only the new entries above and the [R025 source ledger](../../round025/dances/sources.json) supply counts. The search cannot exclude other labels embedded in unscreened works.

## What transferred

Use one fresh bass downbeat in a complete monophonic lower bar. The primary observation is continuous sustain **past pulse two's onset**. Extend the same pitch through contiguous tie continuations. A fresh strike of the same pitch exactly on pulse two is a repetition. Count early endings separately. Of bars with a contiguous second attack within the measure, observe whether it repeats or moves by one or two semitones. A rest ends the opportunity. No repeat expansion, bar crossing, generated work or assigned hand is involved.

Hold out each whole composer. Give equal weight to works within a composer, then composers. For each binary observation, add half a success and half a failure to the sum of composer rates and divide by the number of composers plus one. Compare that estimate by title, pooled across both names and using the opposite name. Both names must be available in the training fold at the exact written meter. The decision diagnostic uses the closer unsmoothed composer mean. It sees an entire work's rate and cannot classify a single live attack. In [results](results.json), each `pieces` row gives the observed rate, nearest-title credit, pooled loss, title loss and swapped loss. Lower log loss in nats is better.

| 3/4 sustain | Bars | Composer mean | Pooled | Title | Swapped |
|---|---:|---:|---:|---:|---:|
| Chaconne, 7 works, 6 composers | 867 | .441 | .711 | .706 | .760 |
| Passacaille, 2 works, 2 composers | 303 | .693 | .722 | .659 | .740 |
| Chaconne, distinct lower bars | 369 | .274 | .599 | .603 | .622 |
| Passacaille, distinct lower bars | 83 | .358 | .662 | .665 | .661 |

The initial Brier losses improve from .259 to .256 and .264 to .233. Neither improvement survives collapsing the same within-work intervals and durations after transposition. The unsmoothed nearest-title rule gets .833 and .500 composer-balanced accuracy in the first two rows. Holding out shared editors and catalog relatives preserves the initial loss direction. The strict same-role check has no two-sided coverage. The organ pedal, reductions, keyboard scores and instrumental basses are different populations.

The Lully chaconne has only **two** eligible bars. Ten start with lower chords, thirty have other lower polyphony and two fail tie checks. Its passacaille has 167 eligible bars. Supplementary checks after seeing that imbalance remove works with fewer than ten observations and isolate the [R028 keyboard set](../../round028/dance/README.md). The broad advantage remains after removing the tiny cases. In the five-work keyboard set, title loss is worse for both dances even before collapsing repetitions. Distinct keyboard bars give sustain rates of .361 and .358. Repetition, first-step and short-span tests also fail to improve both titles in the primary comparison.

**6/8.** Keeping Purcell's unlabeled second part outside the main comparison leaves only Bach on the sicilienne side, even after adding BWV 1035. No same-title training support remains when holding out Bach. Including Purcell gives just three eligible downbeats, no contiguous second attacks, and worse held sustain loss on both sides.

**12/8.** In the expanded check, 7/9 eligible Handel Siciliana second attacks and 11/14 Vivaldi ones move by step. The work-then-composer mean is .782, against .264 in the four gigues. Title reduces log loss from .751 to .571 and .775 to .621 respectively, with successful nearest-title discrimination on all six works. There are just three composers in total. Handel occurs on both sides. His gigue is also excluded when predicting his Siciliana. On the external [Couperin concerts](https://doi.org/10.5281/zenodo.15027239) only 5/19 and 4/11 do this. The pooled loss is .700, title .917 and gigue .624. Both external movements favor the opposite prediction. They share one composer.

## Next use

Condition an upper-part probe on the **actual written first bass span and motion**. Compare the same bass under a fixed meter, clock, seed and hand commitments. Separate a sustained principal, a repeated pitch and an occupied passing step before asking if the title still predicts a second upper attack. Keep recorder, reduction, pedal and continuo labels visible. More independent same-role passacailles and 6/8 siciliennes are needed. The [earlier pulse](../../round024/style/README.md) and [beat carry](../../round027/styles/README.md) studies illustrate the same small-source risk.

## Reproduce

From the repository root with the pinned local archives and R025 catalog in place, run sequentially. Only metadata and aggregate lower counts are saved under ignored `local/round033/bass`. The checks include tied versus repeated keys, gaps, pickup and meter boundaries, masking of lower chords, held-out reversals and transposed bar equivalence. No two selected sources share a checked eight-bar transposed lower signature. This screen requires at least three distinct written bars, excludes gaps and repeat boundaries and has just four eligible signatures for the new Handel movement. It cannot establish independence of shorter borrowings.

~~~sh
D=pretrain/round033/bass
for script in survey headings lower
do
    .venv/bin/python -IB "$D/$script.py" || exit 1
done
.venv/bin/python -IB "$D/measure.py" | cmp - "$D/results.json"
.venv/bin/python -IB "$D/check.py" | cmp - "$D/sources.json"
~~~

Retain [PDMX attribution](https://doi.org/10.5281/zenodo.15571083), individual credits in the ledgers, and the DCML Couperin edition notices. Its README states CC BY-NC-SA 4.0 and its citation record specifies CC BY-NC 4.0. Preserve both notices and the share-alike terms.
