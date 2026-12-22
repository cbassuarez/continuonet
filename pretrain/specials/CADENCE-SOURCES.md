# A minor arrival on the fifth

The strongest example here is a place where all four singers stop. In Dominique Phinot’s *Missa Si bona suscepimus*, [Gloria, mm. 114–116](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0012_2.mei#L6374-L6549), count four quarters into m. 115. The bass falls B♭3–A3. The tenor moves D4–E4, the contratenor G4–A4 and the superius E5–D5–C5. The four voices sing the last syllable of *Spiritu* on **A minor** for four quarters, rest together for two, then resume on *in* with the very same pitches. All five movements end with D in the bass. The [Kyrie, m. 35](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0012_1.mei#L1635-L1732) gives that A a C♯.

That distinction matters for a player. The upper G rises to A in both passages. The choice between C and C♯ belongs to another part. The supplied score can specify that choice. A model trained to recognize the approach alone has little basis for overriding it.

## How much of this survives in other music?

The old *clausula in mi* has a descending semitone and a rising whole tone. [Megan Kaes Long, §2.1](https://www.mtosmt.org/issues/mto.22.28.3/mto.22.28.3.long.php) explains the contrapuntal roles. For this study the descending voice must be the written bass, and an upper part must move directly up a written second of two semitones into an actual octave or compound octave. Call this the **direct pattern**. This test deliberately misses embellished approaches.

The following counts use [CRIM](https://crimproject.org/), read only after the step model was fitted. The arrival snapshot includes every sounding staff, even if that staff rested at the preceding bass. To approximate a fifth above the governing final, require at least three available movements of the mass, all with the same terminal bass pitch class. The arrival must be seven semitones above it modulo the octave. This is a proxy. A movement’s last bass cannot establish the mode, the local key or the rhetorical function of a passage by itself.

| Successive filters on the direct pattern | Minor third | Major third | Neither | Work groups |
|---|---:|---:|---:|---:|
| All 337 arrivals | 186 | 27 | 124 | 38 |
| Exactly root, third and fifth sounding | 66 | 23 | 0 | 31 |
| Also a fifth above the common final bass | 6 | 6 | 0 | 6 |
| Also followed by a rest in the bass | 3 | 4 | 0 | 4 |
| Also followed by silence in every voice | 1 | 0 | 0 | 1 |

The last row identifies Phinot. It supports the possibility of a minor arrival within the requested rule. It provides no reliable frequency estimate. The accidentals are those of the encoded editions. The classification does not resolve *musica ficta* or attribute the later term “half cadence” to the composers.

* Annibale Padovano, *Missa Domine a lingua dolosa*, Credo. All four available movements have a last bass A. At [m. 37](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0044_3.mei#L3108-L3307) the bass moves F3–E3 under A4–G4, D4–E4 and A3–B3. At [m. 203](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0044_3.mei#L16078-L16240) the same bass reaches E with G♯3, B3, E4 and B4. Each bass rests afterward while upper voices continue. The CRIM title field spells the first word *Domina*. The [catalogue title](https://www.hyperion-records.co.uk/mw.asp?mw=K8_K11) uses *Domine*.
* Palestrina, *Missa Spem in alium*, [Credo, m. 80](https://github.com/CRIM-Project/CRIM-online/blob/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0/CRIM_Mass_0038_3.mei#L4520-L4647). F3–E3 under D5–E5, A4–G4 and A3–B3. All five available bass endings are A. The E-minor triad lasts two quarters before another singer moves. The bass continues without a rest.
* In [Dowland, *Lachrimæ Antiquæ*](https://www.vistamaremusica.com/data/dowland-j/lachrimae/score.php), the XML half-bars X2, X4, X6 and X7 each contain F3–E3. At X2 the altus takes E4–D4–C4–D4–E4 across the two bass attacks. At X4 the cantus takes D4–E4 while the altus holds A3. G3 and B3 are present as well, so simply naming the arrival E minor hides the fourth. At X7 the altus takes D4–E4 and the cantus holds A4. The third is absent at the attack. A comparison of endpoints misses these differences.
* Schütz, *Ich danke dem Herrn von ganzem Herzen*, SWV 284, [mm. 56–58](https://github.com/DCMLab/kleine_geistliche_konzerte/blob/b3cc43d4ffc9a141b85400ab460aaeb95c29ea4a/notes/op08n03swv284_Ich_danke_dem_Herrn_von_ganzem_Herzen.notes.tsv#L303-L331). Over E♭3–D3 the singer rises C4–F4 at m. 57. The [analysis](https://github.com/DCMLab/kleine_geistliche_konzerte/blob/b3cc43d4ffc9a141b85400ab460aaeb95c29ea4a/harmonies/op08n03swv284_Ich_danke_dem_Herrn_von_ganzem_Herzen.harmonies.tsv#L122-L129) gives iv6–v in G minor. One written upper voice establishes the third. No editorial half-cadence label accompanies it.

### Two analyses of a single keyboard score

Frescobaldi’s *Toccata cromaticha per l’elevatione*, *Fiori musicali* 12.16, comes with two editorial analyses at exactly the same 199 positions. The [A-minor reading](https://github.com/DCMLab/frescobaldi_fiori_musicali/blob/e17de917111e900929db785bfa2d0313968ca5d4/harmonies/12.16_Toccata_cromaticha_per_l%E2%80%99elevatione.harmonies.tsv) opens on v and ends on V. The [E-Phrygian reading](https://github.com/DCMLab/frescobaldi_fiori_musicali/blob/e17de917111e900929db785bfa2d0313968ca5d4/harmonies/12.16_Toccata_cromaticha_per_l%E2%80%99elevatione_phrygian.harmonies.tsv) opens on i and ends on I. Only the first analysis enters the data. The two readings offer a check on the distinction between absolute pitches and their function.

[In m. 25](https://github.com/DCMLab/frescobaldi_fiori_musicali/blob/e17de917111e900929db785bfa2d0313968ca5d4/notes/12.16_Toccata_cromaticha_per_l%E2%80%99elevatione.notes.tsv#L274-L285), F3–E3 and D4–E4 give the direct pattern. But the other lower voice holds A3 and the top takes C♯5. Both analyses hear an A-major chord in second inversion on that E. A player that recognizes the pair of steps must still respect the other fingers.

## What trained each decision

### Written parts

[The extractor](cadence_sources.py) uses the earlier project’s training-side repertoire, then [the new split](work-splits.json) partitions these materials by work group before any fitting. The two JSONL files have a combined 86,982 windows in 635 scores from 375 work groups and 37 composer identifiers. A group can be a sonata, mass, cycle or single piece. Individual voices and adjacent measures are dependent. Other player components have seen many of these scores.

| Repertoire | Bass semitone windows | Direct pattern | Whole tone, five or seven semitones |
|---|---:|---:|---:|
| Josquin Research Project | 17,790 | 888 | 58,931 |
| *Il Lauro Secco* | 313 | 25 | 1,143 |
| Monteverdi | 256 | 17 | 883 |
| Frescobaldi | 708 | 37 | 1,260 |
| Schütz, first book | 488 | 10 | 1,952 |
| Corelli, Op. 1 | 859 | 36 | 2,399 |
| **Total** | **20,414** | **1,013** | **66,568** |

Each window joins successive, contiguous attacks of the same bass part. Data preserve the spelling of steps, tie-joined durations, metric position and each linked upper part’s intervening attacks. The endpoint of a held pitch repeats in the path, with the attack flag false. Of 23,042 adjacent semitone opportunities, 1,997 had a lower part crossing at an endpoint and 631 had no upper part sounding at both ends. The remainder include 94 chromatic changes of the same letter. Onsets and durations use an exact quarter clock of 10,080 ticks during conversion. The first and last positions are observations. Interior rests invalidate a continuous line. Overlapping or uncertain voices are excluded, including the polyphonic bass of SWV 298. The Corelli instrumental doubling bass is excluded. The organ reference is the lowest written layer. Repeats stay folded.

### Editorial function and actual sounding third

[The harmonic extractor](cadence_source_tonal.py) requires a root-position major or minor harmony on a fifth above the global or local center in the [DCML analysis](https://github.com/DCMLab/standards). It checks an exact bass attack matching that root with an adjacent preceding bass. The focus on new attacks misses arrivals realized only over a held bass. Annotations for ambiguous simultaneities, inconsistent basses, discontinuities and uncertain keyboard ties are kept in separate exclusion logs. In keyboard polyphony the lowest sounding key must be newly struck and unambiguous on the lower staff. Upper suspensions can occur within the annotated harmony.

The sources with cadence marks supply 2,376 aligned entries in 84 scores. Of 1,327 primary-fifth entries without an added seventh in the inversion field, 115 have a half-cadence mark, all major. Of 121 perfect or imperfect authentic marks on the primary fifth, 37 have minor quality. The remaining observations include two evaded marks and 1,089 without a cadence mark. An unmarked position is evidence about the edition’s marking practice. The split keeps Peri’s entire opera together and the Couperin collection together. Op. 3 of Corelli is a separate transfer check, previously a development set elsewhere.

The earlier Monteverdi, Frescobaldi and Schütz editions have no explicit cadence marks on the selected material. Their 1,125 positions are separate. [The independent note check](cadence_source_thirds.py) re-reads every original notehead for the 956 primary-fifth entries. It includes tied pitches and upper parts silent at the preceding attack. **550** have a third confirming the analysis. **359** lack an immediate third and show no later third during the same bass and harmony. **47** lack one at the attack and acquire one before the earlier of the next harmony and bass release. No immediate third contradicted the analysis. There is a single written upper part sounding at 243 of the 956 observations. The delay flag is diagnostic only.

The training fold has 266 confirmed triadic examples after excluding crossing, including only 14 descending semitones, eight with a minor third. The test fold has just one such descent, with a major third. [The third check](third-checks.json) shows higher test loss than using the home mode alone. Keep a specified minor third. There is insufficient support for automatically choosing this exceptional reading.

### Independent written-part transfer

[The frozen score check](cadence_source_checks.json) reports mean negative log likelihood in nats, first within each work and then across works. Lower is better. The short model conditions on the bass movement and the starting interval. The longer one adds register and written durations. This check uses no new fit. Peri also contributes to the separate cadence-mark model. CRIM has been used by an earlier component. Dowland’s seven closely related pavans are one group.

| Source | Semitone voice pairs | Short | Longer | Starting a major sixth above a descending semitone, short → longer |
|---|---:|---:|---:|---:|
| CRIM, 148 movements in 39 masses, 23 composers | 10,836 | 1.397 | 1.232 | 920 pairs, 1.568 → 1.428 |
| Peri, *Euridice*, six scenes including prologue | 152 | 2.060 | 2.089 | 9 pairs, 2.285 → 1.847 |
| Dowland, seven pavans, 21 strains | 441 | 1.850 | 1.866 | 23 pairs, 1.808 → 1.650 |

The longer model loses to the short one across semitones in Peri and Dowland. Even on the major-sixth subset it loses in five CRIM masses. The table tests motion of a written part, without a claim about the preferred keyboard realization.

## Reproduction and credits

From the checkout root, use Python 3.14. The following commands read the pinned archives in the original private research layout. For an independent input directory pass `--data DIR` to the extractors and `--archive DIR/mei4.zip` to the MEI reader. Supply `dowland.zip` to the Dowland reader. Derivatives, scores and detailed checks stay in the ignored data directory. The transfer script reads the fitted weights and verifies the inputs against the model reports. To run in a new output directory pass `--out DIR` to each extractor, then `--data DIR`, `--dowland /path/to/dowland.zip` and `--archive /path/to/mei4.zip` to the last command.

~~~sh
.venv/bin/python -B pretrain/specials/cadence_sources.py
.venv/bin/python -B pretrain/specials/cadence_sources.py --other
.venv/bin/python -B pretrain/specials/cadence_source_tonal.py
.venv/bin/python -B pretrain/specials/cadence_source_tonal.py --dev
.venv/bin/python -B pretrain/specials/cadence_source_thirds.py
.venv/bin/python -B pretrain/specials/cadence_source_dowland.py
.venv/bin/python -B pretrain/specials/cadence_source_crim.py
.venv/bin/python -B pretrain/specials/cadence_source_checks.py --out local/specials/cadence-data/checks.json
~~~

* [Period ledger](../../player/PERIOD-CREDITS.json) gives exact member digests, splits, editions and credits for `jrp.zip`, `seils.zip`, `monteverdi_madrigals.zip` and `frescobaldi_fiori_musicali.zip`. Jesse Rodin and Benjamin Ory, [Josquin Research Project](https://josquin.stanford.edu/data-access-and-reuse/), accessed 22 December 2026, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). E. Parada-Cabaleiro and colleagues, [SEILS](https://github.com/SEILSdataset/SEILSdataset/tree/eee8b937270fb116c9a785ee9d972ea9fec0ed3d), CC BY-NC-SA 4.0. Preserve individual encoding credits and [source conditions](../../player/PERIOD-LINES.md).
* DCML publications use `repository_name.zip`. [Corelli](https://github.com/DCMLab/corelli/tree/57d37305a31d3ff7e4be298edb1f6d0eb010447d), Op. 1 and Op. 3 only, credits [Hentschel, Moss, Neuwirth and Rohrmeier, 2021](https://doi.org/10.5281/zenodo.5624417). [Schütz](https://github.com/DCMLab/kleine_geistliche_konzerte/tree/b3cc43d4ffc9a141b85400ab460aaeb95c29ea4a), Op. 8, [Peri](https://github.com/DCMLab/peri_euridice/tree/f02fc6643ac489776aaed5418c1109e88381648f), [Scarlatti](https://github.com/DCMLab/scarlatti_sonatas/tree/7750a6086db69c48e5e65f71565d24bd0f68513a), K. 1–30 where available, [Couperin](https://github.com/DCMLab/couperin_clavecin/tree/3bd00fc56d3473b26f1bea5fe50d1a1f2458c462) through prelude 7, Monteverdi and Frescobaldi credit [Hentschel, Rammos, Neuwirth and Rohrmeier, 2025](https://doi.org/10.1038/s41597-025-04976-z). Peri annotations by Davor Krkljuš, reviewed by ST. Further individual credits are preserved in the [score ledger](../../player/REENTRY-CREDITS.json), [answer ledger](../../player/ANSWER-CREDITS.json) and generated audit files. The repositories state CC BY-NC-SA 4.0 and their citation records CC BY-NC 4.0. Preserve both notices. The combined training adaptation carries [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The scripts check the exact archive hashes. Re-zipping identical contents can change an archive hash.
* [Citations, The Renaissance Imitation Mass](https://github.com/CRIM-Project/CRIM-online/tree/539ad908d886e6c351ae379ef6c968620b12c410/crim/static/mei/MEI_4.0), Richard Freedman, Haverford College and CESR, CC BY-NC 4.0. Use the individual MEI files at the top of `mei4.zip`, selected and checked by URL and SHA-256 in the [ledger](../../player/REENTRY-CREDITS.json). Phinot editors Vincent Besson, Marco Gurrieri and Richard Freedman. Padovano editors Pyrros Bachimas, Vincent Besson and Michael Winter. Palestrina *Spem in alium* editors Kévin Roger and Vincent Besson. The conversion verifies the original octave convention, every part’s mean pitch, measure lengths and joined ties. These sources supply transfer diagnostics only.
* [John Dowland, *Lachrimæ*](https://www.vistamaremusica.com/download/Dowland_Lachrimae_XML.zip), Maurizio M. Gavioli, 2011, VM 3, rev. 1.0, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The separate diagnostic adapts the five consort parts of the first seven pavans by joining ties and aligning voices at changes of bass. It excludes the lute. The derived Dowland data retain the same BY-SA terms and do not contribute to the weights.
