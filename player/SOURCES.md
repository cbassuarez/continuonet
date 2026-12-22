# Credits and adaptations

The ACoRD-derived keyboard models and demonstrations are provided under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Retain attribution, identify modifications and use noncommercially under the same terms when sharing adaptations. See [the included license text](ACoRD-LICENSE.txt). Original materials keep their own terms. The separate TAVERN collection and its piano-only models retain CC BY-SA 4.0. The two earlier score editions used for external prediction retain CC BY-SA 3.0.

## Aligned performance MIDI

Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). [ACoRD – Aligned Continuo Realization Dataset](https://hdl.handle.net/11234/1-5963), LINDAT/CLARIAH-CZ at Charles University. [Project](https://adamcho14.github.io/acord.github.io/), [Basso Continuo Goes Digital](https://zenodo.org/records/16946799). CC BY-NC-SA 4.0. The original ZIP is unchanged. SHA-256 is `4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c`. Adaptations include estimated alignments, normalized timing, pitch statistics, linked gestures, excerpting, resynthesis and model training. The model uses relative playing gestures, an approach also discussed in [On Every Note a Griff](https://arxiv.org/abs/2601.20478).

## Written keyboard variations

The [score archive and edition notes](studies/variation/Ground-sources.md) document the three additional works. The adaptations include section-level statistics, rhythmic and melodic paths, transposition, fitting to keyboard constraints and training a reward model. The record identifies the original files.

- J. S. Bach, BWV 582, typeset by Urs Metzger, [Mutopia 741](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=741), public domain.
- [Handel, HWV 430d](https://doi.org/10.5281/zenodo.14996996), von Bülow edition, and [Couperin, Chaconne légère](https://doi.org/10.5281/zenodo.15027239), Gouin and Tom Schreyer. DCML datasets by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. The derived collection uses CC BY-NC-SA 4.0.

The extended two-hand roll is a free keyboard adaptation after [Royer, Pièces de clavecin, 1746, Marche des Scythes, printed page 22](https://vmirror.imslp.org/files/imglnks/usimg/a/ac/IMSLP300147-PMLP54515-Royer_-_Pieces_de_Clavecin%2C_Premier_Livre_-1746-.pdf#page=26). Its orchestration, frequency and restrictions are implementation choices. No Royer continuo manual or performance recording supplied training labels.

## Additional upper lines and timing

[Scoring and edition notes](studies/repeats/README.md) give the alignment protocol and attribution. Bach BWV 769 comes from [Urs Metzger’s public-domain edition](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=768). We compared the first four movements phrase by phrase. The three older score sources above also supplied aligned soprano motion.

Johanna Devaney, Claire Arthur, Nathaniel Condit-Schultz and Kirsten Nisula, [TAVERN](https://archives.ismir.net/ismir2015/paper/000261.pdf), [archived revision](https://github.com/jcdevaney/TAVERN/tree/7cc65dc5365603a92376af50ac71491bea7a16ae). The default V9 memory selector in studies/repeats/tavern/context9.npz learns relationships among upper-staff phrases solely from these piano variations. The earlier dense.npz model there uses the same material. The original ZIP, license, [description](studies/repeats/tavern/README.md) and selectors are separate in studies/repeats/tavern under CC BY-SA 4.0. The keyboard policy, performance calibration and reinforcement adjustment are stored separately.

The two external scores from Mutopia supplied notation MIDI for the prediction tests. Bach BWV 988 was engraved by JD Erickson, Benjamin D. Esham and Hajo Dezelski, and Marcello Op. 2 no. 13 by Björn Sothmann. See the [complete edition manifest](studies/blind9/manifest.json) for attribution and original source links. The score files and their adaptations retain CC BY-SA 3.0. The player never trained on these two editions.

Dirk Moelants, [The Performance of Notes Inégales](https://biblio.ugent.be/publication/2913928), Music Perception 28(5), 449–459 (2011). The [published gavotte results](https://backoffice.biblio.ugent.be/download/2913928/6774376), pp. 452–454, provide aggregate eighth-note ratios. Timing transfer, persistence across passes, the handling of sixteenths and all eligibility decisions are implementation choices.

## Where the bass comes from

The short prompt in D minor and the two-chord exercise in C are newly written. The other exercise grounds in the training scripts are editorial prompts.

- [The Division Flute, Part II, p. 4](https://s9.imslp.org/files/imglnks/usimg/5/58/IMSLP79264-PMLP160577-versao_final.pdf#page=23). The anonymous ground has four attacks and a repeat sign. Two Fs sound together at the last attack. The [index](https://s9.imslp.org/files/imglnks/usimg/5/58/IMSLP79264-PMLP160577-versao_final.pdf#page=3) counts fourteen divisions for recorder. I kept the bass and count, supplied the 4–3 and other figures, and wrote a new keyboard realization. [Transcription](inputs/walsh.json).
- [Monteverdi, Zefiro torna, 1632, p. 24](https://vmirror.imslp.org/files/imglnks/usimg/b/ba/IMSLP409301-PMLP110045-monteverdi_scherzi_1632.pdf#page=26). I took the second, recurring bass pattern, divided the written values by four, and supplied figures, G major signature and a last tonic. The new solo ciaccona uses this cell throughout. The vocal work itself changes course. [Both bass readings](inputs/zefiro.json).
- [Marini, Op. 22, 1655, bass part, p. 26](https://vmirror.imslp.org/files/imglnks/usimg/4/41/IMSLP418198-PMLP322777-Marini_Op_22_D.pdf#page=26). First statement in the Prima parte including its pickup, values halved. The print varies the octave in the next statement. I repeated the first reading, supplied the figures and used a two-flat signature. The [assembled parts, p. 56](https://vmirror.imslp.org/files/imglnks/usimg/6/60/IMSLP185662-WIMA.980c-marop22sc.pdf#page=56) informed the delayed F-sharp. [Transcription](inputs/marini.json).
- [Ewald Demeyere on the Folia](https://essaysonmusic.com/the-folia/). The late 16-bar pattern provided the bass. The seven statements, accompaniment and divisions are new. This is a treatment of a common scheme.

## Sound

Versilian Studios, [Versilian Community Sample Library](https://versilian-studios.com/vcsl/), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The included [manifest](instrument/samples.json) identifies the sampled English Zuckermann kit harpsichord, key returns and Renaissance organ 8-foot rank. Lossless extracts are stored as FLAC. The render measures sample tuning, resamples notes, models releases and adds a deterministic stereo room to the harpsichord. The organ uses the recorded room. These are sample-based instruments. No commercial recording or performer-specific recording of Frescobaldi enters this version.

## Cadence choices

The treatment of an unwritten dominant third and the optional major final third draws on the discussion of Banchieri in [Unfigured Italian basses](https://continuo.ca/files/Unfigured%20Italian%20basses_0.pdf#page=3) and the Bismantova material in the [Milanuzzi edition notes](https://s9.imslp.org/files/imglnks/usimg/8/8f/IMSLP92060-PMLP189427-CarloMilanuzzi_Dall%27Albero_ESTRATTO_Rugginenti.pdf#page=61). The option called italian implements one reading. Explicit thirds, open fifths, the treatment of evasion and the strength of the closure are implementation choices. [Reitze Smits on triple meter](https://www.reitzesmits.nl/en/accentverplaatsingen-in-driedelige-maatsoorten-bij-bach/) illustrates cadential regrouping. The requirement for audible changes at three positions and the restrictions on new ornaments are editorial. The short cadence and hemiola exercises are original.

## Right-hand models in version 10

The new ACoRD adaptations align raw key releases and bass attacks, recover short upper and inner contours, retain representative timing vectors and fit pitch-transition and support-release probabilities. The source IDs in models/figura10.json refer to aligned score positions and note indices in the original MIDI. The learned policy adjustment in models/weave10.json uses complete generated performances. These adaptations and the newly realized recordings use the noncommercial share-alike terms above. The two comparison openings isolate attacks already present in the generated MIDI. The F exchange and all controls in inputs/demos.json are realization exercises. The first three fits use score IDs 001–003 with 004–005 for evaluation. Separate older phrase and instrument sources remain as described above.

## Version 11

The new ACoRD adaptations recover three-part attack and release histories, fit early and boundary decisions, estimate linked cadence behavior and retain ornament shapes and timing curves. The score-derived passages use the listed Bach BWV 582 and BWV 769, Handel and Couperin sources. The generated performances, extracted patterns and fitted adaptations follow the noncommercial share-alike terms at the top of this file. The new D minor and organ examples are original exercises.

The instrument manifest now includes the CC0 VCSL 4-foot organ pipes. The extra harpsichord choir is synthesized from tuned samples of the 8-foot register. The shifts of manual, blend, action limits, scale layout and use of unmarked closing thirds are choices made for this player.

## Version 12

The upper-staff pitch paths, written divisions and beat classes use the four keyboard works credited above. BWV 988 and Marcello supply external notation checks. The ACoRD adaptations fit pulse length, late attacks, pair spacing and key release. The matched openings use written bass and aligned harmonic readings from ACoRD 004 and 005. The inégales option applies the published gavotte averages above as a prior. Applying them to other meters and shorter notes is an editorial choice.

The reinforcement examples are new generated performances. No player supplied preference labels. The short G exercise, timing comparisons and altered readings are tests of this player. The exposed parts in Transfer come from its own MIDI. The new model adaptations, examples and recordings follow the noncommercial share-alike terms above.

## Version 13

The four written sources for scalar diminution are BWV 582 and 769, HWV 430d and Couperin’s Chaconne légère. The new adaptations extract contiguous upper lines, step patterns, distances, metrical positions and written durations. Some short ornament candidates are reflections of earlier patterns. Reflections supply possible fingerings and carry no additional evidence of a player preference.

The new gesture, rate, relative timing and pulse models use the original ACoRD MIDI and local alignments credited above. The player stores relative timing residuals with references back to the original take. Gesture labels describe keyboard motion inferred by the software. The six-figure exercise, the ground realizations and all the comparisons are newly generated. The reinforcement rewards, rhythm substitutions and examples of long extrapolated shakes are implementation choices. No performer supplied preference ratings. No audio from a commercial recording was used to fit these changes.

The CC BY-NC-SA 4.0 terms above apply to the new ACoRD adaptations, models and demonstrations. Original source and instrument licenses are retained.

## Version 14

- The historical notes separate the sources on Santa María, Diruta, Agazzari, Couperin and others from the player's own timing and continuation choices. These are readings of specific examples. Pitches, rates, fingering constraints and the choice of how to extend an unmarked bass remain interpretations.
- [French harpsichords](corpus14/french/README.md) and [the independent Lebègue collection](corpus14/supplement/README.md) list performers, editions, recording numbers, licenses and retrieval checks. David Joseph Stith's CC0 performances supplied the included acoustic measurements. Times and approximate pitch labels are estimates made for this project. Only the two unchanged, separately licensed held-out recordings by Robert Schröter and María Cueva Méndez travel in the archive. They supply test measurements during a rebuild. The organ study yielded few usable patterns and supplied no training data.
- [Couperin score tables, editions and original terms](corpus14/score/README.md) document DCMLab’s two collections. Adaptations extract written upper parts, connect ties, and fit a conditional model of motion after a step. Retain the noncommercial share-alike terms with these adaptations. John Sankey's MIDI archive and copying conditions apply separately to the two original, unchanged ZIP files. These are for aggregate external checks only. No Sankey audio, timing donor or adapted MIDI is supplied.
- The broader ACoRD extraction uses the original archive credited above. Adaptations of that data and generated performances retain CC BY-NC-SA 4.0. The new reinforcement data are generated keyboard performances. The V14 timing work uses no modern piano performances. The frozen earlier model of phrase relationships from written TAVERN piano variation scores remains in the memory system.

### Repeating the V14 acoustic scan

The normal build uses the bundled CC0 measurements. To rescan, use a disposable copy. Obtain the original files and check the hashes in each recording guide. Place each in the corresponding folder with the documented filename, keeping the two existing held-out files. Run from the player directory.

~~~sh
python3 -B sound14.py corpus14/french/*.mp3 corpus14/french/*.ogg corpus14/supplement/*.flac corpus14/pipes/*.ogg
python3 -B beats14.py --from-audio
~~~

The acoustic scan uses ffmpeg and NumPy. A rescan creates a local peaks directory. Original recordings retain the terms in each guide. The package omits the intermediate peak tables and the large CC0 and organ recordings. The ordinary rebuild does not contact a server.

## V15 harpsichord recordings and finger tests

See [performer weights and model evaluation](TIMING15.md). The additional sources are listed by performer, album or work, with original download locations, licenses and recording identifiers.

- [Magnatune](corpus15/magna/README.md) includes 22 albums, with a conservative cut of the last 35 seconds of each published track to exclude announcements.
- [Internet Archive and Wikimedia Commons](corpus15/commons/README.md) include recordings by John Gibbons, Martha Goldstein, Elisabetta Guglielmin and Simone Stella.
- [IMSLP and Sala del Cembalo](corpus15/imslp/README.md) include Fernando De Luca’s performances of Book I of Frescobaldi’s Toccate e Partite, including Toccata quarta. The seven detected alternating figures in that track refer to the whole performance. The analysis makes no attribution to its opening chord.

V15 stores measurement tables, pitch estimates and relative time curves. The original new recordings remain at their source sites. Credits identify the performers whose recordings were measured. No performer evaluated the player. Independent waveform checks use original recordings for auditing only. [The contact model](FINGERING.md) gives the sources for hand geometry and the assumptions behind the finger changes.

To rescan with the originals, use the exact source hashes in each index. Extract the two smaller groups using sound14.py with the indexed stems. Run scan15.py on the Magnatune files with the m15_ stems and an MP3 extension. Then use `python3 -B beats15.py --collect` as described in the timing report. For a normal offline rebuild the included tables suffice.

## V16 · Written voices and played responses

[Craig Stuart Sapp’s digital edition of 370 Bach chorales](https://github.com/craigsapp/bach-370-chorales/tree/5010adee06e7ca977f25d1ab48d61e76e5065d29) © 2009 Craig Stuart Sapp, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The original archive includes the editor’s credits and license. The adaptations comprise a parsed score, removal of duplicate bass and rhythm settings, a model of phrase boundaries and part motion, and a conditional distribution of the movement of three upper voices. This material supplies written examples. For MIDI timing and observed keyboard motion see [the ACoRD study](PLAYERS16.md).

Historical examples and source pages describe the musical choices behind the exercises. The new realization prompts are editorial examples. The demonstrations use synthesized instruments. The organ and harpsichord recordings share the same pitch standard. Files with “prior” in the name were rendered with V15 for comparison.

## V17 · Ornament execution and melodic continuity

The [library manifest](corpus17/library.txt) gives the URLs, SHA-256 hashes, page counts and sizes of the 13 PDFs and one public article saved from the named Chrome tabs. One duplicate tab for C. P. E. Bach was counted once. The original downloads are stored separately in Ornament-Sources. The model bundle contains analytical transcriptions and notes. The notes distinguish a printed example, a rule in the surrounding text and an editorial interpretation.

* French keyboards covers d’Anglebert and Couperin. Diémer’s eight examples are a later editorial comparison.
* German keyboards covers J. S. Bach, C. P. E. Bach and Marpurg.
* Italian and Iberian keyboards covers Diruta, Santa María I and Frescobaldi. The second book of Santa María supplied counterpoint context.
* [Tartini, translated and edited by Sol Babitz](https://dn760109.eu.archive.org/0/items/treatiseonorname00tart/treatiseonorname00tart.pdf#page=12), PDF 12–13, distinguishes trill endings and the different purposes of final, half and deceptive cadences. The treatment of bowing, left-hand pressure and dynamics is instrument-specific. No key attacks or harpsichord dynamics were inferred from it.
* [Tsonka Al-Bakri and Aziz Madi on Saint Lambert](https://journals.najah.edu/media/journals/full_texts/6_5.pdf#page=24), PDF 24, discusses adjacent fingers and changes in fingering according to context. This secondary account supplies no measured performances. The physical checker still uses the assumptions in [FINGERING.md](FINGERING.md).
* [Evan Shinners’ English translations of Frescobaldi](https://wtfbach.substack.com/p/frescobaldis-rules-for-the-keyboardist) help compare the prefatory advice. One piece of advice appearing in multiple editions or translations earns no extra observations. Praetorius in this download is volume I, retained for reference.

The new melodic interval model refits counts from [the Couperin editions](corpus14/score/README.md) and the chorale edition credited above. The plate model fits a separate discrete distribution to the transcriptions. Repeated intervals in written sources and extracted performance timings are counted in separate units. A model-selected contour is transposed to the current voice, and its duration and touches are adapted. These realizations are new study performances. All credits and adaptation terms above remain applicable.

## Continuo 18

The V18 bar forecast uses the aligned [written variations and chorale phrases](studies/repeats/README.md). The ornament exit model reads notated Couperin examples. The key release model uses ACoRD measurements. The MIDI reader has no access to the ornament plans. Matched runs of prior players are synthetic comparisons, with no additional recordings or listener ratings. V17 transcriptions and measurements are retained for reproduction. Their printed-gesture player remains separately selectable.

## Continuo 19

The new correction combines the ACoRD source above with Craig Stuart Sapp’s Bach chorales and hand-checked observations from David Schulenberg’s [Figured Bass Practice](https://schulenbergmusic.org/figured-bass-practice/). The player uses keyboard contact measurements, inferred triads and small selections of worked voicings, transformed to relative movement features. It retains the attribution and noncommercial share-alike terms of the ACoRD and Sapp adaptations. The practice book and its musical examples remain the author’s work.

The worked training inputs came from the four-part openings of 3.4 in [illustration 3.16](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_chapters.pdf#page=20), and the [appendix](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_appendix.pdf#page=3) readings of 3.5, 3.6 and 4.2. [Exercise 3.8](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_exercises.pdf#page=6) and the [two four-part readings](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_appendix.pdf#page=4) are evaluation material. The supplied AABB prompt expands the repeats and normalizes the figures. Its performance is generated. The tempo, ornaments, register and the 20% engineering threshold are editorial choices. Exercise 4.3 is an additional bass prompt. No full book, worked answer files or raw performance archives are required for inference.

The credits for the earlier releases describe the training workspace. The inference archives omit those source downloads and older demonstration sets. The smaller Events edition also omits the sample bank.


## V20 ornament observations

The new training pipeline reduces the first staff of each digital edition to opportunities for a fresh attack, associates graces with their hosts and fits probabilities of printed categories from motion, beat, duration and earlier observations. It uses the ACoRD realization archive above for performed choices and timing of short gestures.

The digital datasets are by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. See [keyboard studies](https://doi.org/10.5281/zenodo.14984598) and [concert collections](https://doi.org/10.5281/zenodo.15027239). The source metadata contains the edition, annotator and review credits for each work. Both upstream READMEs specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), and the CITATION.cff files state CC BY-NC 4.0. This adaptation retains both notices and the attribution, noncommercial and share-alike terms of the upstream READMEs.

Sources are [couperin_clavecin](https://github.com/DCMLab/couperin_clavecin/tree/3bd00fc56d3473b26f1bea5fe50d1a1f2458c462) and [couperin_concerts](https://github.com/DCMLab/couperin_concerts/tree/49efcdd24c39d48bf009d60f8aa3bbc1a1d9713a). Each notes.tsv file also matches the prior V19 score archive’s individually recorded SHA-256.

The harpsichord gap and continuation fits reuse V15 peak measurements. They group gestures by recording and balance performers. The independent recording check uses two further works played by David Joseph Stith. Audio provenance and credits are in [Archive and Commons](corpus15/commons/README.md), [Magnatune](corpus15/magna/README.md), [IMSLP](corpus15/imslp/README.md), [Couperin](corpus14/french/README.md), [Lebègue](corpus14/supplement/README.md) and [the timing study](TIMING15.md). The player carries fitted coefficients and pooled timing residuals. No training recordings or digital score archives are included.

## Sources for the V21 reader

The new conditional continuation, texture and activity estimates use further adaptations of [ACoRD](https://hdl.handle.net/11234/1-5963) as credited above. The alignment supplies the written bass, timing anchors and performed upper contacts. The new work estimates voice count and movement from those contacts, freezes grouped comparisons of alternate realizations, and fits conditional probabilities. No performer supplied labels for the lead or endorsed generated performances.

The separate model for continuing a written part adapts modern transcriptions of music by Frescobaldi, Monteverdi and Renaissance composers, along with encoded counterpoint examples. [Period lines](PERIOD-LINES.md) records the editions, changes, terms, exclusions and source weights. The [item-level ledger](PERIOD-CREDITS.json) keeps attribution for the individual scores. Please keep these two files with the derived historical model. The archive contains statistics and reduced transposable contours. Original score archives and keyboard recordings stay in the training workspace.

## Upper voices after a two-key grip

The additional [R009 ledger](REENTRY-CREDITS.json) records titles, editors, availability notices, normalized work groups and revision hashes. R009 derives bounded frames of sounding keys, labels arrivals after a pair, filters ambiguous continuations and fits probabilistic coefficients. No original MIDI performance or complete score is part of this distribution. The performance timing uses the ACoRD credit and noncommercial share-alike terms above.

* Written part links include the previously documented Josquin Research Project editions, Frescobaldi, Monteverdi and Il Lauro Secco. Also see [CRIM](https://crimproject.org/), Citations, The Renaissance Imitation Mass Project, and its [MEI releases](https://github.com/CRIM-Project/CRIM-online/tree/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0). The retained credit records list the editors, distributors and the [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) notices of the admitted editions.
* The [Schütz](https://github.com/DCMLab/kleine_geistliche_konzerte), [Couperin](https://github.com/DCMLab/couperin_clavecin), [Pergolesi](https://github.com/DCMLab/pergolesi_stabat_mater) and [Scarlatti](https://github.com/DCMLab/scarlatti_sonatas) releases come from DCMLab. Credit Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier, [A corpus and a modular infrastructure for the empirical study of (an)notated music](https://doi.org/10.1038/s41597-025-04976-z), and the authors, editions and specific citation records in the ledger. Preserve the noncommercial and share-alike conditions on adaptations of these releases.
* Alternative score priors use [Yoshio Sakurai’s editions](https://imslp.org/wiki/Category:Sakurai,_Yoshio), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and selected score exports from [PDMX](https://doi.org/10.5281/zenodo.15571083). The ledger identifies each credit, source and declaration. Selected timing predictors did not retain the auxiliary score term. Source credit and independent performance authorship are separate questions.

Retain the [ACoRD terms](ACoRD-LICENSE.txt) and original notices. The mixed R009 adaptations retain the noncommercial and share-alike conditions described above.

## Additional sources for local bar and supporting-part prediction

The [bar ledger](BAR-CREDITS.json) records the source URL, title and identifier for each edition. The [partitions](BAR-SPLITS.json) include the editions used only for evaluation. The MusicXML and MIDI material is from [PDMX](https://doi.org/10.5281/zenodo.15571083), restricted here to entries marked CC0 without the archive's license conflict flag. The three earlier Bach and Handel editions retain their original notices above. The new work derives attack patterns, bar alignments, local conditionals and relative keyboard contours. The performance software proposes only contours from the training split.

The [answer ledger](ANSWER-CREDITS.json) maps contributing works to these editions, to [the earlier movement and re-entry ledger](REENTRY-CREDITS.json) and to the additional [Scarlatti edition](https://github.com/DCMLab/scarlatti_sonatas). The earlier ledger includes the metadata for [Corelli](https://github.com/DCMLab/corelli), [Schütz](https://github.com/DCMLab/kleine_geistliche_konzerte), [Sweelinck](https://github.com/DCMLab/sweelinck_keyboard) and [Bach](https://github.com/DCMLab/bach_en_fr_suites). Retain the original credits, licenses and noncommercial share-alike conditions. The new work joins ties, follows separate upper parts across bass spans, assigns three motion categories and fits conditional parameters. The answer model predicts relations in the written music. None of the 38,725 training questions for this component is labelled as a recorded performer choice.

The player remains for research. No raw scores, performer takes or listener judgments are required for inference.
