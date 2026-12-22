# Evidence for memory across variations

Run **python3 episodes8.py** from the package root to verify the source files and regenerate results/source8.json. These inputs are fully written scores. Repeated notes, passages, and variations are dependent observations.

## Baroque material

These seven series cover 48 aligned excerpts in four works, with 3,427 fresh upper attacks and four notes tied across the left cut, for 3,431 note observations.

[Source and edition details for BWV 582, HWV 430d and Couperin](../variation/Ground-sources.md) accompany their original archive. The reader checks the entire score archive against the existing manifest and rebuilds the phrase boundaries before extracting upper-staff events. A negative local onset denotes a note that was already held at a cut. All end times are clipped at the right boundary. Grace symbols receive no separate attacks. Written register, rests, ties and rhythmic subdivisions are retained. The part containing the highest sounding key can vary within the selected upper staff.

- **Bach, BWV 582.** Theme and twenty numbered variations of 24 quarters each. The final extra quarter is omitted. The pedal-only theme has an empty right hand and is preserved in the timeline. The original upper-family voice assignment follows the written organ score, including hand crossings.
- **Handel, HWV 430d.** Air and five variations. The Air opens with a single quarter of bass alone, so its aligned excerpt starts at quarter 1. All six then place cadence annotations at relative quarters 7, 15, 23 and 31. Variation V has an additional closing section of 16 quarters, omitted here. The parser uses each file’s last ending, without adding repeats.
- **Couperin, Chaconne légère.** Only the five homologous eight-bar refrain statements enter the aligned set. These start at quarters 0, 36, 84, 162 and 174. The time signature is 3/8 and each statement is 12 quarters long. The contrasting episodes and extensions remain accessible via episodes8.episode_spans(). The default training code also places earlier contrasting twelve-quarter blocks in the history. These blocks supply context only. The six-quarter link and closing extension are excluded. Exact written returns occur in this score.
- **Bach, BWV 769.** Supplemental organ chorale transfer from [Urs Metzger's public-domain Mutopia edition, C. F. Peters, Leipzig](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=768). [LilyPond score](https://www.mutopiaproject.org/ftp/BachJS/BWV769/bwv769/bwv769-lys.zip), [matching notation MIDI](https://www.mutopiaproject.org/ftp/BachJS/BWV769/bwv769/bwv769-mids.zip) and [metadata](https://www.mutopiaproject.org/ftp/BachJS/BWV769/bwv769/bwv769.rdf) are archived unchanged. The reader checks the voice assignments in the source and independently verifies the corresponding octave-doubled organ stops in the MIDI. Only the original pitch tracks contribute notes.

The chorale supplies **four related examples from a single additional work**. In each, a single eight-note chorale phrase anchors upper-staff material from variations I to IV in order. All four examples share one holdout group. The chorale moves from pedal in I and II to soprano in III and back to pedal in IV. Variation V rearranges the material and is omitted. Upper tracks are 1, 1, 1+3 and 1 respectively, counting the conductor track as zero. The chorale landmarks come from tracks 5, 5, 1 and 7. This is transfer from a chorale canon, with no assumption of a literal ostinato.

| Variation | Phrase starts in original quarters | Metrical conversion |
|---|---|---|
| I | 10.5, 34.5, 58.5, 82.5 | Scale 12 quarters in 12/8 to 16 comparison units |
| II | 10, 30, 50, 70 | 16 quarters in 4/4 |
| III | 14, 38, 62, 86 | 16 quarters in 4/4 |
| IV | 14, 58, 98, 142 | 16 quarters in 4/4 |

The first variation starts each excerpt halfway through its doubled opening chorale tone, aligning the following six tones and the arrival. All four outputs measure one chorale pulse as two comparison units and preserve local subdivisions proportionally. In variation II the second and third tones of phrase 1 arrive one quarter late. Their verification landmarks follow those written arrivals. The reader verifies all 128 corresponding chorale pitch classes, keeps the written upper notes unwarped within each excerpt and skips the intervening connective music. The cuts supply matched samples for a melodic transfer test. They do not preserve each complete movement's duration.

## Separate external holdout

[Johanna Devaney, Claire Arthur, Nathaniel Condit-Schultz and Kirsten Nisula, TAVERN, ISMIR 2015](https://archives.ismir.net/ismir2015/paper/000261.pdf). [Repository at the archived revision](https://github.com/jcdevaney/TAVERN/tree/7cc65dc5365603a92376af50ac71491bea7a16ae). Original score material and any TAVERN score adaptations retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the corpus’s own LICENSE. The independent archive can be kept in studies/repeats/tavern/TAVERN.zip for offline checks. Its source files are unchanged. The V8 Baroque selector excluded these scores. In V9 these scores alone train the default phrase selector, kept separately in tavern/context9.npz.

To restore that optional input in a distribution that omits it, run from the package root.

~~~sh
mkdir -p studies/repeats/tavern
curl -fLsS https://codeload.github.com/jcdevaney/TAVERN/zip/7cc65dc5365603a92376af50ac71491bea7a16ae -o studies/repeats/tavern/TAVERN.zip
python3 -B studies/repeats/kern.py
~~~

The archived branch snapshot has SHA-256 b95d85bb3f1e5c0f4ea6df772928d247243485abd93153f0550d6be2fba4fc63. GitHub archive root names differ by URL. The reader accepts the same pinned tree when its normalized file manifest matches 5e33ba71a4ddd95968c4d78de361ec57c8fe2837d0241bee3e237c63ec8807e5. The manifest hashes paths below the archive root, a zero byte and binary SHA-256 file digests in sorted path order.

The Humdrum reader takes only score files, never the duplicate annotations. It maintains rational clocks per spine, verifies simultaneous rows and barlines, and rejects malformed splits, discrepant merges, unresolved ties and incomplete clocks. The upper staff follows staff 1, an explicit right-hand designation, or the last spine in standard two-staff order where staff numbering is absent. Split voices retain staff membership. The reader joins ties, removes grace attacks, coalesces unisons and groups by work and phrase number. Each run requires at least four consecutive variations with equal duration, meter and internal bar phase. Missing variations end the run. This is an operational proxy for phrase alignment. A repeated ordinal and meter need not imply identical harmony.

Of 1,110 score phrase files, 480 contribute 22,134 upper-staff note events in 58 matched runs from 19 works. The remainder fail the synchronization, meter, bar-phase or minimum-run criteria, or use nonstandard numbering. Run the parser for exclusion counts. These later scores provide the piano-only fit for V9. They give no direct evidence of continuo performance.
