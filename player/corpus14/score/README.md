# François Couperin · written upper parts

These 100 engraved movements cover two complete DCMLab datasets. Nine are harpsichord studies from *L’art de toucher le clavecin*. The other 91 are upper parts from the concert collections and *Le Parnasse*. The four books of *Pièces de clavecin* are outside these datasets. The concert parts include ensemble writing. The files supply written pitches, note values and ties. They have no performed timing, improvised ornament or fingering labels.

## Sources

- [L’art de toucher le clavecin](https://doi.org/10.5281/zenodo.14984598), [DCMLab release](https://github.com/DCMLab/couperin_clavecin/tree/3bd00fc56d3473b26f1bea5fe50d1a1f2458c462). The editorial sources credit Les Éditions Outremontaises, 2005.
- [Concerts Royaux](https://doi.org/10.5281/zenodo.15027239), [DCMLab release](https://github.com/DCMLab/couperin_concerts/tree/49efcdd24c39d48bf009d60f8aa3bbc1a1d9713a). The first four concerts use Pierre Gouin’s edition, Les Éditions Outremontaises, 2006, with corrections and figures by Tom Schreyer. The repository credits Tom Schreyer for typesetting *Les Goûts-Réunis*.
- Both corpora are by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. Their [2025 Scientific Data report](https://doi.org/10.1038/s41597-025-04976-z) describes the project. The source metadata preserves individual annotation and review credits.

The upstream README badges specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) while both CITATION.cff files state [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). This study retains both notices and uses the attribution, noncommercial and share-alike terms for its adaptations. Original terms remain with the source materials.

## Extraction and verification

The included tables.zip retains the original note tables, piece metadata, README and citation files byte for byte under shorter top-level directory names. The manifest records source URLs, commit IDs, SHA-256 hashes of downloaded archives and individual extracted files. The compressed table archive has SHA-256 `edca8086da769b5efd17ac69ddf17aad5b93164ee42437c84d50205ff62593e9`. When reconstructing from the pinned commit URLs compare the per-file hashes. The original harpsichord archive was obtained via the main branch and alternate ZIP roots can change archive hashes.

Run `python3 -B score14.py` from the player directory. Each call to `score14.streams()` yields a group, a unique source stem and a list of MIDI pitch, onset and duration in quarters. Group identifiers are clavecin, c01 through c14 and parnasse. All parts on staff 1 are retained. The parser uses quarterbeats_all_endings and never unfolds repeat signs. Alternate endings appear in page order once each, so 22 movements with alternate endings can contain transitions across printed options that a performer would skip. The metadata records those endings in volta_mcs.

The two source archives together contain 22,472 staff-1 note rows. Of these, 866 exact same-pitch tie continuations join a preceding note at the same score instant, preferring the same voice. Five unmatched starts and five unmatched continuation endpoints keep their written values without extending across gaps. Simultaneous written unisons merge into the longest hold in 105 cases. This produces 20,403 principal attacks. An additional 1,098 grace notes retain their original pitch and nominal onset in `score14.streams(graces=True)`. They precede principal attacks at the same onset and carry zero duration. No execution speed is assigned.
