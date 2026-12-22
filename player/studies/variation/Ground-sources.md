# Written models for a complete set of variations

The three works offer different kinds of evidence. Only the Bach traces successive statements of an eight-bar ground. The Handel shows alternation between registers in a later keyboard edition. The Couperin shows how a refrain can return after progressively longer episodes. None documents an improvised performance.

## Findings

- **Bach.** Both variations 8 and 15 have 96 attack instants in 24 quarter notes. The average number of simultaneously sounding pitches falls from 3.55 to 1.00. Variation 16 restores the pedal and averages 3.71 pitches. Variation 17 has 143 attack instants. The final variation has 93, yet sustains 4.95 pitches on average. Rhythmic speed and fullness can peak at different times.
- **Handel.** Across variations 1–4, the upper staff supplies 59%, 38%, 74% and 37% of new pitches respectively. The fifth extends to 48 quarter notes in this edition, following four 32-quarter variations.
- **Couperin.** Between the 12-quarter refrain passages come episodes of 24 and 36 quarters. A six-quarter extension precedes a 60-quarter major-mode episode. The minor refrain then returns exactly, followed by another written version of the refrain and a seven-quarter closing extension.

## Boundaries and checks

**J. S. Bach, BWV 582.** [Mutopia 741](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=741), typeset by Urs Metzger from C. F. Peters 8656. Public domain. See also the [Netherlands Bach Society](https://www.bachvereniging.nl/en/bwv/bwv-582) on the eight-bar theme and [BYU’s overview](https://organ.byu.edu/wp-content/uploads/2018/11/the-architecture-of-the-passacaglia.pdf) on the twenty variations. For boundaries use the actual engraved double bar in Mutopia.

The first C pickup is quarter 0. New statements start every 24 quarter notes, at beat 3 of bars 8, 16, …, 160. The final statement includes the extra closing beat up to the double bar after bar 168 at quarter 505. The ensuing fugue is excluded. All twenty variation numbers have a corresponding marker in at least one timed source voice. One soprano comment places variation 19 a bar early. The alto, bass and pedal entries and the recurring theme support quarter 456. The unaltered pedal onset-and-pitch pattern returns in variations 1–4, 6–8, 16, 17, 19 and 20. The theme can move out of the pedal or change shape elsewhere.

The parser reads six written LilyPond voice blocks, including ties, tuplets, rests and multiple simultaneous notes. It is specific to this source. The MIDI adds simulated organ stops, so it serves only as a check. All 323 pedal notes agree in pitch and time. Of 2,603 distinct manual pitch-onset pairs, 2,599 agree at written pitch or the MIDI’s added octave. The four others overlap the same pitch already held in the score. The remaining four MIDI-only pairs are two appoggiaturas doubled at the octave.

**G. F. Handel, HWV 430d.** [DCML keyboard corpus](https://github.com/DCMLab/handel_keyboard), [data DOI](https://doi.org/10.5281/zenodo.14996996). Each of the six files supplies a complete section. Follow the last ending, omit earlier voltas and leave repeat signs unexpanded. The score metadata cites [IMSLP 85857, Hans von Bülow’s 1880 edition](https://imslp.org/wiki/Suite_in_E_major,_HWV_430_(Handel,_George_Frideric)#IMSLP85857). Its register and doubling reflect this edition. Use it only as a secondary comparison.

**François Couperin, Concert royal III, Chaconne légère.** [DCML Concerts Royaux](https://github.com/DCMLab/couperin_concerts), [data DOI](https://doi.org/10.5281/zenodo.15027239). The typesetting is by Gouin with corrections and figures by Tom Schreyer. This is the two-staff score. The script uses the written order, omitting the opening repeat sign. Boundaries are at quarter offsets 0, 12, 36, 48, 84, 96, 102, 162, 174, 186 and 193, with pickup notes belonging to the following phrase. Rondeau markings, the major/minor changes and cadence annotations guide segmentation. Every interior boundary is half a quarter after an annotated cadence onset. The written notes and durations at 162 and 174 duplicate the statements at 0 and 84 respectively. The cuts into episodes and extensions are analytical choices.

## Reuse

Run `python3 measure.py` with Python 3.10 or newer, standard library only. It checks `scores.zip` against `record.json` and recreates `series.json`. The included source archive preserves only the relevant files and repository notices. Optional `python3 collect.py` rebuilds that compact archive from the specified source addresses with curl.

Each work has an ordered `cycles` array. Index 0 is the opening statement. `position` runs from zero to one. `start_q` is local to each source file. All times use quarter notes. The grid rows are [offset, upper attacks, lower attacks, pedal attacks]. For Bach these are the soprano and alto family, tenor and bass family, and pedal. Part assignment follows the source voices even at staff crossings. For the other works it follows the written staves. These do not establish the player’s fingering. Ornament signs and grace notes receive no added attacks.

`notes` counts distinct pitch-onset pairs. `attacks` counts onset instants. Their rates have the suffix `_per_q`. Simultaneous unisons count once, retaining the longer note. `mean_active` and `peak_active` measure distinct pitches sounding together, including held ties. Pitch limits and median use new pitches. `chord_fraction` uses instants with at least two new pitches. `short_fraction` uses attacks lasting at most a sixteenth note. `repeat_fraction` counts pitches attacked again within one quarter inside the section. `upper_fraction` is the upper part’s share of new pitches. `final_attack_hold_q` measures time from the last attack to the boundary.

`rhythm_similarity` is overlap between successive distributions of onset spacing, quantized at 96 ticks per quarter. `contrast` averages bounded changes in seven texture features with explicit scales in the script. `return_to` selects the most similar non-adjacent earlier grid. `return_similarity` is the Dice coefficient on complete grid rows. It ignores pitch and final duration. A low-scoring nearest match carries little evidence of a structural return.

## Credits and terms

DCML data by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. See [the 2025 corpus paper](https://doi.org/10.1038/s41597-025-04976-z) and each dataset’s README and CITATION file in the archive. Both README files specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Their citation metadata uses CC BY-NC 4.0. This package follows the README’s stricter share-alike terms for the DCML-derived grids, excerpts and measurements. Changes include sectioning, merging ties and unisons, removing grace notes and computing summary features. The Mutopia score remains public domain.
