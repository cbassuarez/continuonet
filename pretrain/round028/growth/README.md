# Which chords carry a roll?

**Keep rolls explicitly requested. Keep the R026 sign predictor for earlier repertoire.** Extra piano scores improved ornament prediction across six held Schumann groups. The gain reversed on the Bach suites, Rameau and both reserved Scarlatti sets. On rolls, chord shape carried more information than the full preparation fit on Chopin. There was too little independent evidence for an automatic upper-hand stroke.

[Plan](PLAN.md) · [Inventory and costs](inventory.json) · [Edition ledger](ledger.json) · [Rolls](rolls.json) · [Upper signs](signs.json) · [Sensitivity](sensitivity.json)

## What grew

The roll comparison reopens all 129 retained R026 training MusicXML editions under the same chord rule as the additions. The upper-sign comparison uses the entire R026 training bank, including DCMLab, and its exact original single-host rule. Count a chord once, irrespective of how many keys carry the sign. Do not sum the two tasks.

| Training unit | Prior | Added | Combined | Factor | New held separately |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upper chords eligible for roll study | 173 | 5,105 | 5,278 | 30.5× | 3,782 |
| Explicitly rolled chords | 14 | 114 | 128 | 9.14× | 376 |
| Upper ornament hosts | 111,567 | 48,046 | 159,613 | 1.43× | 50,531 |
| Marked or grace hosts | 1,370 | 635 | 2,005 | 1.46× | 779 |

The order-of-magnitude gain applies to possible roll sites. Explicit rolls still come from only seven older and eight additional training groups. Of those 114 new marks, 79 occur in Liszt. The 5,105 grips themselves span 63 groups. Upper signs come from 70 additional training groups, 42 with marks.

### Selection and rights

- [Source screen](screen28.py) and [reader](stream28.py) use local material exclusively. Records from [PDMX](https://doi.org/10.5281/zenodo.15571083) by Phillip Long, Zachary Novack, Julian McAuley and Taylor Berg-Kirkpatrick require CC0 or public-domain marking, an explicit false conflict flag and matching metadata license and source URL. See the per-edition credits and checksums in the ledger. Old PDMX records keep their [R026 attribution and limitations](../../round026/banks/README.md). New candidates require a keyboard instrument hint, a named older composer and a work number. Review title, attribution, song name and subtitle for alterations or other media. Omit flagged works, including suspect composer credits. A catalogue name or opus is fallible.
- [ASAP](https://github.com/fosfrancesco/asap-dataset/tree/afc815c75c42e83a79c03feb6da8a35e77d4c6b8) by Francesco Foscarin, Andrew McLeod, Philippe Rigaux, Florent Jacquemard and Masahiko Sakai, ISMIR 2020, supplies separately licensed written piano scores. Use selected old keyboard works only. Exclude Bach, prior timing-study material, repeated editions when identifiable, and recent repertoire. No individual performances, audio or MIDI files enter this bank. The [R026/DCMLab archive credits](../../round026/banks/inventory.json) cover the earlier notation controls, including the CC BY-NC 4.0 notices in the DCMLab citation files. Keep these adaptations under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for local research. No score files or pitch sequences are published.
- Of 254,077 PDMX records, 222,856 met the rights flags. The new screen gave 330 PDMX and 149 ASAP candidates. Keep complete opus or catalogue groups together. Reserve Chopin, Haydn, Schumann and Czerny by composer. Compare uppermost pitch and relative timing across informative 17-attack windows, ignoring key and global tempo. Preserve every retained R026 edition. Reject the whole new file on any prior match or training match to a reserved file. Reject exact duplicates and at least 20% overlap within an allocation. Check old bar, answer, movement, reentry and S01 identifiers. No prior positive ID appeared on the new PDMX files. The earlier dance screen excluded Schumann edition 5930799 from its study. A sensitivity test drops that entire opus.
- The filter excluded 85 prior phrase matches, 8 reserved overlaps, 9 complete duplicates, 77 overlapping editions and 52 archive or notation failures. A scalar pattern can discard an otherwise distinct score. Short edits may escape detection. Of 248 retained additions, 120 training files and 127 held files supply a usable opportunity. One further held file survived decontamination but had no roll site and an ambiguous trill span.
- The single-process extraction took 79.4 seconds and peaked at 206 MiB resident memory on this machine. Private numeric shards and logs occupy about 4 MiB. The roll fit took 0.41 seconds and the upper sign fit and evaluation 1.14 seconds. No transpositions, rendered variants or simulated cues add to the counts.

## Roll transfer

[Fit](learn28.py) on the new training sources, holding earlier material aside to test transfer. Take three to five simultaneous distinct pitches in one upper layer with equal length. Drop doubtful meter, partial bars, ties, cue notes, grace hosts, hidden keys and explicit non-arpeggiation. Label any explicit upper arpeggiation mark and record a simultaneous lower mark separately. A plain chord indicates no such mark in this edition. It supplies no evidence about performance speed or roll direction.

The [portable score model](roll28.py) uses chord count, duration and meter, then span, pitch gaps, register, black keys and simultaneous lower support. The full fit adds the previous clean upper onset, common tones, leaps and written overlap or rest. These represent score geometry. A previous written attack need not correspond to a ready hand. Ridge penalties are 5 on slopes and .2 on intercept. Cap a training group's weight at 600 grips. Report mean log loss per work. Match each marked site to plain alternatives of identical duration and size within its edition, with half credit for ties. Average alternatives per mark, then marks per work, then works per source.

| Held Chopin | Clock and size | Shape | Full preparation | Shuffled within file | Prior-only fit | Combined fit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Loss | .2638 | .2350 | .2569 | .2418 | .2209 | .2409 |
| Matched accuracy | .606 | .747 | .674 | .667 | .569 | .669 |
| Loss without Op. 10 | .1448 | .1369 | .1430 | .1473 | .1625 | .1321 |
| Accuracy without Op. 10 | .671 | .751 | .669 | .626 | .520 | .664 |

The latter two fits and exclusions are follow-up controls. The full fit lost to shuffle on loss. Only Chopin supplied ten matched sites in at least three groups. Haydn supplied 16 in one group. Czerny and Schumann contributed no positive roll signs. Earlier training editions gave only three matched sites across two groups and the earlier external editions had no marks. The [promotion test](PLAN.md) failed.

One Chopin étude accounts for 296 of 376 held marks. Simultaneous lower marks occur at 342 of 376. In the 2,062 held Chopin three-key grips spanning at most an octave with the lowest key at MIDI 48 or higher and no simultaneous lower mark, only **three** chords were marked and two could be matched. Even this screen lacks duration in milliseconds, releases, obligations and verified fingers. Among 186 locally unique upper-grip triples matched across retained and duplicate files with any middle roll mark, 36 disagreed on its presence. These are local descriptor matches, with no claim of definitive textual alignment.

## Upper sign transfer

[Extend the R026 counts](sign28.py) with the added 48,046 training hosts. Preserve its tags, smoothing and per-group cap of 800. The shuffled control permutes only new labels within each edition. The clock uses expanded duration and phase counts. Below are group-balanced log losses in nats per attack. For comparability the Brier score in [the full table](signs.json) is the binary mean squared error, half the R026 sum over both classes.

| Held work family | Hosts | Marks | R026 | Clock | Shuffled additions | Expanded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Schumann | 7,434 | 108 | .07738 | .08264 | .07283 | **.06842** |
| Haydn | 10,172 | 363 | .14706 | .15981 | .14040 | .13554 |
| Chopin | 28,743 | 252 | .09590 | .09368 | .08280 | .08700 |
| Czerny | 4,182 | 56 | .06710 | .07765 | .07069 | .06756 |
| Bach suites | 29,497 | 668 | .06897 | .09265 | .07318 | .07196 |
| C. P. E. Bach | 32,447 | 1,681 | .19445 | .20460 | .18335 | .18181 |
| Later Scarlatti | 9,336 | 191 | .08849 | .10229 | .09722 | .09220 |
| Rameau | 3,250 | 239 | .22421 | .29475 | .25505 | .25039 |

Only Schumann improved loss, Brier and positive-host loss over R026, clock and shuffle with at least ten marks in three or more groups. Every Schumann group improved in loss against R026. Positive-host loss fell from 4.393 to 3.472. The result held in both archives and after dropping Op. 68. A [follow-up check](check28.py) permuting new labels within edition and exact duration gave .07013 or higher in all 32 permutations. This is a diagnostic on the winning collection. Haydn and C. P. E. Bach improved loss but had slightly worse Brier scores. No earlier collection cleared the sign test. The later piano expansion provides evidence for a distinct repertoire. It does not justify increasing automatic ornaments in continuo.

## Replay

Run sequentially from the checkout with the pinned local archives.

~~~sh
.venv/bin/python -IB pretrain/round028/growth/screen28.py
.venv/bin/python -IB pretrain/round028/growth/stream28.py
.venv/bin/python -IB pretrain/round028/growth/learn28.py
.venv/bin/python -IB pretrain/round028/growth/sign28.py
.venv/bin/python -IB pretrain/round028/growth/check28.py
.venv/bin/python -IB pretrain/round028/growth/test28.py
~~~
