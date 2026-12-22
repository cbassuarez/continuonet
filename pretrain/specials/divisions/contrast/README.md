# Do half cadences sound more florid in the written parts?

**Corelli sometimes packs a flurry into the last quarter before V.** The evidence is too sensitive to the time window and bass rhythm to support a general increase in ornamentation. In 45 of his 97 matched half cadences, no eligible violin attacks even once inside that quarter. Peri supplies one opera with a similar last-quarter tendency. The [protocol](PROTOCOL.md) required replication by collection. That condition failed. No training took place here.

## Hear the difference in the score

In Corelli Op. 3 no. 4, first movement, the same half-quarter bass duration precedes two downbeat arrivals in B minor.

* At [m. 17](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/notes/op03n04a.notes.tsv#L386-L401) both violins move in sixteenths into the [half cadence](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/harmonies/op03n04a.harmonies.tsv#L104). One plays B4–D5–C♯5–B4–A♯4 and the other D5–F♯5–E5–D5–C♯5. The last bass move is E3–F♯3.
* At [m. 21](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/notes/op03n04a.notes.tsv#L498-L508) the [authentic close](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/harmonies/op03n04a.harmonies.tsv#L127-L129) takes C♯5–B4 against B4–A♯4–B4. The last bass move is F♯2–B2. The pair was selected to illustrate a striking contrast after counting.

A descending semitone gives a different figure in [Op. 1 no. 6, second movement, m. 10](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/notes/op01n06b.notes.tsv#L191-L202). The bass repeats G3 before F♯3. The first violin turns B4–C♯5–B4–A♯4, the other moves B4–C♯5. The tonic can be just as active. In [Op. 1 no. 10, third movement, m. 13](https://github.com/DCMLab/corelli/blob/57d37305a31d3ff7e4be298edb1f6d0eb010447d/notes/op01n10c.notes.tsv#L190-L204) the second violin gives D5–E♭5–D5–C5–B♭4 over a G minor close.

Peri’s [scene 5, m. 3](https://github.com/DCMLab/peri_euridice/blob/f02fc6643ac489776aaed5418c1109e88381648f/notes/peri_euridice_scene_5.notes.tsv#L21-L27) carries G4 into the final quarter, then F4–E4–D4. This single half cadence raises the scene-balanced mean. The largest scene has 17 of the 24 half cadences.

## How much more movement?

Each number is the average count of new notes **strictly inside the last written quarter** per continuously sounding upper part. Neither boundary counts. The run measure below does include the step onto the landing. A tie never adds an attack. We average parts within a cadence, cadences within each arm of a movement and movements within a sonata, then give each paired sonata equal weight. Only movements with both labels enter. Intervals resample whole sonatas 10,000 times. Differences subtract the home tonic PAC/IAC from HC.

| Collection | Paired movements / works | HC / tonic cadences | HC | Tonic | Difference and 95% interval | HC higher / tied / lower works |
|---|---:|---:|---:|---:|---:|---:|
| Corelli Op. 1 | 30 / 10 | 54 / 102 | .462 | .316 | +.146 [−.040, +.338] | 6 / 2 / 2 |
| Corelli Op. 3 | 29 / 12 | 43 / 88 | .479 | .241 | +.238 [−.020, +.541] | 7 / 1 / 4 |
| Peri *Euridice* | 5 / 1 | 24 / 43 | .868 | .201 | +.666, one opera | 1 / 0 / 0 |

Across all eligible cadences before matching, Corelli Op. 1 gives 49 internal attacks in 106 HC parts and 133 in 325 tonic parts. Op. 3 gives 45 in 82 and 86 in 291. Peri gives 16 in 24 and 14 in 45. The 169, 154 and 45 eligible tonic cadences respectively include 67, 66 and 2 lacking a same-movement HC. All 121 eligible HC labels fall on major harmonies. The separate local authentic arrivals on the global fifth include 22 minor in Op. 1 and 18 in Op. 3. They provide no direct measurement of minor HC treatment.

With exactly the same preceding bass length inside each movement, Op. 1 has 26 HC and 51 tonic cadences in nine sonatas, difference +.144 [−.116, +.481]. Op. 3 has 22 and 39 in eleven, +.134 [−.203, +.489]. Peri has 22 and 34 in four scenes, +.419. Each shared duration receives equal weight within the movement. Matching by whole work without movement gives +.075, +.220 and +.356. In the first quarter **on** the arriving bass with the harmony sustained, Op. 1 gives −.133 [−.242, −.037], Op. 3 gives +.094 [−.094, +.380] and Peri gives zero in both arms.

For a bass falling by a diatonic semitone into HC, the matched quarter differences against tonic closes are +.133 [−.121, +.343] in Op. 1 (29 HC, 58 tonic, seven works) and +.127 [+.005, +.261] in Op. 3 (24 HC, 56 tonic, nine works). The respective step runs change by −.063 and +.072. Only one such HC occurs in Peri. This is a bass approach proxy. It requires no particular contrary motion above it.

## Exploratory pooling after the collection checks

| Corelli, matched within movement | Sonatas | HC / tonic | HC | Tonic | Difference in attacks per part per quarter and 95% interval |
|---|---:|---:|---:|---:|---:|
| Last quarter | 22 | 97 / 190 | .471 | .275 | +.196 [+.027, +.389] |
| Last quarter, equal preceding bass duration | 20 | 48 / 90 | .548 | .410 | +.138 [−.088, +.385] |
| Previous two quarters | 22 | 93 / 183 | .666 | .622 | +.044 [−.132, +.242] |
| Previous two quarters, equal preceding bass duration | 20 | 47 / 90 | .759 | .833 | −.074 [−.299, +.151] |
| First quarter on arrival | 21 | 77 / 135 | .154 | .157 | −.003 [−.130, +.179] |

Restricting the final quarter to two continuous violins gives +.261 [+.013, +.590], falling to +.191 [−.110, +.547] at equal preceding bass durations. A part has at least two internal attacks at 15.3% of the work-balanced HC positions versus 2.6% of tonic positions. The mean longest chain of consecutive diatonic steps, including the landing, is 1.193 against 1.134, a difference of +.059 [−.062, +.184]. Pitch span is wider by .385 semitones and stepwise reversals are less frequent by .087 per part. Scales, changes of syllable, counterpoint and the basic resolution can all contribute. These measurements cannot separate performed embellishments. The multiple sensitivity checks have no correction for multiplicity.

## Reproduce

Run from the checkout with the [S01 source archives and credits](../../CADENCE-SOURCES.md#reproduction-and-credits). DCML Corelli and Peri source notices, editorial credits and noncommercial share-alike terms apply. The script checks archive digests and saves member hashes. The [results](results.json) preserve the aggregates, work-level reversals and split counts. Private note paths and exclusion counts remain in `local/specials/divisions/contrast/`. One- and two-quarter windows can include earlier bass changes. On arrival a part need only sustain continuously up to the end of the quarter. Parts below the bass at either endpoint are excluded.

~~~sh
.venv/bin/python -B pretrain/specials/divisions/contrast/compare.py
.venv/bin/python -B pretrain/specials/divisions/contrast/check.py
~~~

Op. 1 has 45 train and nine development HC positions. The S01 test sonatas have 30 tonic positions and **zero** eligible HC positions. Peri is a single training work. Op. 3 is a reused transfer collection. This comparison describes the score sample and supplies no fresh validation claim.
