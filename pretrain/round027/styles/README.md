# When the upper hand leaves beat three clear

**The Bach score contrast is worth hearing in a controlled example. Keep automatic title-based shaping off.** Sarabandes more often let a fresh upper key on beat two last into beat three without another strike. This difference weakens after exact matching for the preceding bar and opening texture. The prediction fails on Corrette's two traverso duets. In 96 verified R026 readings, changing the style label alone never changed the MIDI.

## What was measured

[Plan](PLAN.md) · [Source ledger](sources.json) · [Paired effects and losses](results.json) · [Follow-up controls](checks.json)

Within each suite compare a sarabande and a minuet in written 3/4. On beat one or two require a fresh attack. A carry requires at least one of those newly struck upper keys to continue **strictly beyond** the next beat, with no intervening upper strike or attack on that beat. This concerns written duration. Ties recorded as separate notes can hide a carry. Written ornaments and physical keyboard rolls differ.

The primary sample uses the first sixteen complete bars, collapsing exact repeats and transpositions. BWV 828 failed the four-anchor minimum on beat two of its minuet. Within each movement subtract the first-beat carry rate from the second-beat rate. Then subtract the minuet difference from the sarabande difference. Equal weight goes to each suite.

| Upper part | Sarabande beat 1 | Beat 2 | Minuet beat 1 | Beat 2 | Equal-suite difference |
|---|---:|---:|---:|---:|---:|
| Bach, eight pairs | 4/69 | 17/71 | 7/76 | 2/71 | +28.7 points |
| Corrette, two pairs | 9/27 | 3/19 | 4/28 | 0/24 | −3.1 points |

Seven of eight Bach differences were positive. Three of 256 within-suite title exchanges gave an equally large or larger mean. This permutation diagnostic assumes exchangeable labels. The titles themselves were observational. Taking all distinct bars gives +16.0 points in nine Bach pairs, with 11 of 512 exchanges as large. Neither Corrette pair is positive on the longer comparison.

The fitted question is whether title adds information about **which beat** is prolonged. The baseline sees beat, prior complete-bar attack count and whether more than one key enters together. A second model adds title alone. A third also lets the title effect depend on beat. Fit without either movement of the test suite. Apply the complete Bach fit once to Corrette.

| Equally weighted loss, nats / Brier | Baseline | With title | With title and beat interaction |
|---|---:|---:|---:|
| Bach, held suite | .3171 / .0907 | .3175 / .0900 | .3055 / .0877 |
| Corrette, external | .5888 / .1588 | .5675 / .1565 | .6055 / .1571 |

**Why stop here?** The [additional controls](CONTROLS.md) expose fragility. Match each beat within a suite for the same prior activity bin and single versus multiple opening keys. Only six Bach pairs remain and four point in the expected direction, +12.6 points with 12 of 64 swaps as large. Single-key anchors alone yield +9.7 points in five pairs. Excluding the entire collection improves the English and French suite comparisons, but held partita loss increases from .299 to .331. Removing shared four-bar runs changed nothing. No such match appeared. Instrument, edition and composer all change together in the external check.

## What is independent

The local [PDMX release](https://doi.org/10.5281/zenodo.15571083) provided 20 CC0 MusicXML files and 22 named movements. Both metadata sources must agree, with no catalog conflict or open dispute. BWV 815 and 817 are cropped at explicit titles inside complete suites. The Bach encodings say Harp and use two staves. Use their first staff and Corrette's first traverso. Neither the playback tempo markings nor a recording entered inference.

No selected file ID occurred in the nine earlier fitting or evaluation ledgers screened. Earlier English and French suite editions occur as **test** material under movement names. Six partita IDs appeared in the R010 MIDI inventory. Nine suites have different movements in the R025 dance fit. Only BWV 815 and Corrette suite 3 lack a known fitted sibling there. Rameau's apparent pair already entered the earlier bar fit and was excluded. Independence is at the named movement level within the checked ledgers. The data cannot support a claim of eleven completely new suites, composers or performances.

## A playable test

On an unchanged two-quarter harmony starting on beat two of 3/4, try letting an upper key sound through beat three with the rest of the upper hand quiet. Contrast a moving figure there. For a separate control put the same choice on beat one. Keep harmony, prior releases, hand assignments and written resolutions intact.

[The native check](playback.json) sent both instruments, two placements of the long harmony, eight seeds and three style labels to the frozen R026 reader. Its minuet label resolves to unspecified. All 32 triplets yielded identical MIDI within the triplet. Among 160 long supports, 61 had a right attack at exactly the written start and six carried cleanly. Allow 60 ms for the opening group and 133 supports qualify with 43 carries. This sensitivity matters when transferring written evidence.

[Two organ examples](examples.json) illustrate the sound to test. Reproduce with [player.py](player.py) and `reader.chains(**config(2, 27075, 'sarabande', 'organ'))`. In bar two both upper keys start at 3.288 s and continue beyond 3.970 s. Seed 27071 has four attacks in its corresponding window. These different seeds also produce different clocks. The contrast illustrates possible actions only.

[diagnostic.py](diagnostic.py) provides the eight-coefficient score via `estimate('sarabande', 2, previous_attacks=4)`. On a single fresh key after four upper onsets the fitted probability is .148, against .033 for a minuet. The fit stays outside the player.

## A separate 6/8 test

Five anonymous Siciliano entries carry the Public Domain Mark and appeared among the R025 exclusions. None shared a full shape or eight-bar fingerprint with the 36 fitted scores or one another. The [selection plan](SICILIANO.md) groups them into at most two source families. They may come from one compilation.

The two preselected entries used dotted timing in 15/21 and 37/42 eligible three-onset pulses. These pulses had a known preceding bar and support for both titles. Using the frozen R025 counts, adding Sicilienne to the meter and prior activity reduced log loss from .772 to .654 and .984 to .654. Substituting Gigue yielded 1.061 and 1.477. The [other entries](siciliano.json) range from 1/14 to 38/38 dotted. The 1/14 entry strongly favored Gigue. Predicting whether a pulse gets an interior attack improved in just one primary entry.

For an editorial test, take three equally spaced upper attacks within a dotted quarter. Delay the middle one from one third to halfway through the pulse. Preserve the first and third onsets, tempo, bass, protected resolutions and hand assignments. These scores give no basis for automatically increasing the number of attacks.

## Reproduce

From the repository root with the existing Python environment, local PDMX CSV, metadata and MusicXML archives, prior ledgers listed in [extract.py](extract.py), R025 dance counts and frozen R026 player `536b00dd570f` extracted beside its zip, run

```sh
for script in catalog extract evaluate controls player siciliano check; do
    .venv/bin/python -IB "pretrain/round027/styles/$script.py" || exit 1
done
```

Local intermediate data stay in `local/round027/styles/`. The final check tests beat boundaries, paired arithmetic, the adverse Siciliano variant, MIDI equality and replay of the two organ examples.
