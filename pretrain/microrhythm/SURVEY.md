# Performed timing sources

## French gavotte eighths

[Dirk Moelants, Music Perception 28 (2011), 449–459](https://biblio.ugent.be/publication/2913928) reports an experiment on six gavotte melodies. The musicians were specifically asked for inequality. The scores were stripped of ornaments, and the reported ratios concern metronome conditions. This is evidence about the amount of inequality **once chosen**. It cannot establish when to use it, whether to apply it to sixteenths, or how to play a trill.

[The eight harpsichord rows](moelants.csv) are estimates digitized for this study from [figures 2–4, pp. 453–454](https://backoffice.biblio.ugent.be/download/2913928/6774376#page=5). Figure 2 identifies players 9–16 as the harpsichordists. Players 1–8 are violinists and excluded from the table. The two groups have appreciably different contrasts between strong and weak beats. The paper reports mean contrasts of 1.10 for harpsichord and 1.28 for violin.

- A value is a player's mean ratio of first to second inter-onset interval in an eighth-note pair. A ratio of 1.5 divides a single pair 60/40. Applying this conversion to the **mean ratio** gives a representative split. It cannot recover the mean of the individual splits.
- Figure 3 gives three separate means by half-bar metronome mark. MM 40, 60 and 80 correspond to quarter-note rates 80, 120 and 160. Figure 4 gives four separate means by quarter-note position across tempi. Both describe the same players and performances. No joint cells, event sequence, sixteenth-note ratios or raw timing files were available at the publication link.
- The observed player means across the three tempi are roughly 1.69, 1.64 and 1.63. Across the four beats they are 1.72, 1.59, 1.76 and 1.57. A single downward slope misses player 10, whose inequality increases considerably with tempo. Count players as the sampling units and keep a player's two sets of means together.
- The existing [Continuo prior](../../player/rhythm.py) uses the paper's mixed-instrument averages. That baseline already includes the eight players. Comparisons with it on this table are descriptive. A held-out player fold isolates only a newly fitted predictor. The earlier [conference study](https://backoffice.biblio.ugent.be/download/436857/794506) has matching conditions and totals and supplies no independent replication here.

### Digitization audit

The open-access paper is available from Ghent University. The repository includes only the estimated statistics. SHA-256 of the downloaded PDF was `02522e856026009dd23c8f39b32951fc5e97e9279aa43075c40315f4f1695d1a`. Poppler's `pdfimages -png -f 5 -l 6 moelants.pdf chart` extracts figures 2, 3 and 4 as images 000, 001 and 002. I read the centers of the plotted symbols against their error bars. The linear maps below use the tick marks and account for the slight slope of the printed chart frames. CSV precision facilitates auditing. Treat individual estimates as approximate to about 0.01. For example, at MM 60 for player 10 the chart gives 1.387 and the prose gives 1.38.

From this directory, the following Python reconstructs the CSV values from those readings, checks both margins against the overall player plot and checks the published contrast. The beat counts come from p. 454.

```python
import csv
from statistics import mean

# Pixel ordinates, origin at top left, in ascending order of player number.
overall = [800, 969, 578, 367, 360, 961, 351, 323]
tempo = [[810,812,851], [1101,930,730], [635,707,753], [564,528,645],
         [470,653,601], [885,922,936], [435,596,675], [501,576,581]]
beat = [[667,765,596,752], [725,843,666,931], [472,616,512,673], [424,516,383,468],
        [414,529,306,514], [730,844,744,842], [292,546,326,575], [434,418,398,442]]
with open("moelants.csv") as f:
    rows = list(csv.reader(f))[1:]
assert len(rows) == 8
contrasts = []
for i, row in enumerate(rows):
    ref = 1.2 + (1269 - (996 + 87.2*i - 165)*.004 - overall[i])/1481
    t = [round(1+(1259-(1109+104*i+29*j-170)*.0045-y)/838, 3)
         for j, y in enumerate(tempo[i])]
    q = [round(1+(1141-(1145+109.6*i+23*j-160)*.0029-y)/853.5, 3)
         for j, y in enumerate(beat[i])]
    assert int(row[0]) == i + 9 and list(map(float, row[1:])) == t + q
    weighted = sum(r*n for r,n in zip(q,[34,34,30,36]))/134
    assert abs(mean(t)-weighted) < .002
    assert max(abs(weighted-ref), abs(mean(t)-ref)) < .003
    contrasts.append((q[0]+q[2])/(q[1]+q[3]))
assert round(mean(contrasts), 2) == 1.10
```

## Where to measure ornaments

I looked for downloadable note times or attack-by-attack ornament labels in harpsichord studies, music information retrieval corpora, Zenodo and GitHub. I found several useful sources but could not verify an open set naming each performed French keyboard ornament and giving all its successive attacks.

| Source | What can be measured | Limits and terms |
|---|---|---|
| [Štefunko et al., ACoRD](https://adamcho14.github.io/acord.github.io/) · [archive](https://hdl.handle.net/11234/1-5963) | Actual MIDI key contacts from seven players in 175 takes. The local archive also contains 35 manual bass and 15 manual realization alignment CSVs. | Five works, repeated takes. The alignment fields relate note IDs, with no labels of intention. [Credits, archive hash and CC BY-NC-SA 4.0](../../player/SOURCES.md). |
| [Couperin and other French recordings](../../player/corpus14/french/README.md) · [Lebègue](../../player/corpus14/supplement/README.md) | David Joseph Stith's [L'Art recording](https://imslp.org/wiki/L%27Art_de_toucher_le_clavecin_%28Couperin%2C_Fran%C3%A7ois%29) and [Robert Schröter's fifth prelude](https://commons.wikimedia.org/wiki/File:Couperin_Cinquieme_Prelude_Ordinaire.ogg) allow a same-work check against a written source. | Stith CC0, Schröter CC BY-SA 3.0 as selected in the ledger. Match the work across performers before splitting. Repeated listening and spectral estimates can still confuse simultaneous voices. |
| [Commons and Archive](../../player/corpus15/commons/README.md) · [IMSLP](../../player/corpus15/imslp/README.md) · [Magnatune](../../player/corpus15/magna/README.md) | Multi-performer harpsichord recordings and earlier [local attack estimates](../../player/TIMING15.md). | Track-specific terms in the ledgers. A prefiltered list of alternations cannot recover excluded slow openings or other shapes. Keep source audio outside the code release. |
| [Gingras et al., 2013](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2013.00895/full) | Twelve harpsichordists, including two takes each of François Couperin's *Les Bergeries* and a Louis Couperin prelude on a MIDI-equipped instrument. Particularly promising for repeat comparisons. | I found the methods and results, but no linked public MIDI download or data reuse terms. No contact with the authors was made. |
| [DCMLab, Couperin](https://github.com/DCMLab/couperin_clavecin) | Written attacks, grace sites, voices and score context in nine pieces. | Requires independent performance alignment. [Edition and license notices](../../player/corpus14/score/README.md). |
| [PETAL Goldberg Variations](https://github.com/petal2020/petal_bach_goldberg-variations) | CC0 tempo and repeat data on 76 recordings. | The published tables describe opening tempo and repetitions. They lack the within-ornament attack times needed here. |
| [ASAP](https://github.com/fosfrancesco/asap-dataset) · [(n)ASAP alignment study](https://doi.org/10.5334/tismir.149) | Aligned modern piano performances could test an alignment method separately. | CC BY-NC-SA 4.0. The paper identifies trills and mordents as problem cases. Excluded from harpsichord estimates. |
