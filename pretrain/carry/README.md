# Which keys stay down as the bass changes?

This experiment predicts one subset of the common upper keys, including a release of the entire subset. For each free contact the reader can leave the key available to the next grip or lift it earlier. It may still choose a different next position. Only the keys the player actually held enter later observations. The ordinary `reader.chains` reference is unchanged.

## Run the model

From `player` run `python -EB check_sustain.py`. This verifies the complete B flat ground, a short six-figure realization, a single chord and the consequence of removing one older observation from memory. To generate the ground, use the following example.

~~~python
import reader
import assess10
from pathlib import Path

p = reader.sustain(
    'Bb2*3 | D3:6*1.5 Eb3*1.5 | G2*1.5 Eb3*1.5 | F3:54-53*3',
    finish='Bb2:53*3', key='Bb', meter=3, passes=7, bpm=94, seed=131011,
    rh_options={'school': 'couperin'})
Path('example.mid').write_bytes(assess10.encode(p))
~~~

At slot 16, excluding bass event 8 with `mask28={16:8}` inside `rh_options` changes the estimated chance of holding G from 15.9% to 23.6%. The same random draw crosses that threshold. The notes, clock and releases before tick 28576 match. With all memory present G lifts there and returns at tick 28806. With event 8 hidden the key stays down. The earlier bass event belongs to the second statement and the current one to the third. This verifies dependence on the earlier observation. It cannot establish that a listener prefers one result.

## Reproduce the fit

Use the original [ACoRD archive](https://hdl.handle.net/11234/1-5963) and the Python 3.14 and NumPy 2.4.2 environment used by the player. The [credits](../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../player/ACoRD-LICENSE.txt) apply. The new work comprises extracting cross-bass contacts, fitting conditional distributions over held subsets and replaying the consequences. No performer MIDI is in the repository. From this directory run the following commands.

~~~sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -EB extract.py /path/to/acord.zip
python -EB fit13.py fit
python -EB fit13.py test
cmp results/boundary28.json ../../player/models/boundary28.json
~~~

The input manifest checks the original splits and fitted artifacts. Set `CONTINUO_CARRY_DATA` and `CONTINUO_CARRY_RESULTS` to change the two output locations. Version and library differences can affect exact file digests. The test partition remains separate from fitting. The alignment verifies adjacent bass attacks against actual MIDI. Only pairs with one written figure per bass are used. At 55% of the current interval, take every sounding key above both bass notes that agrees with both harmonies. Earlier contacts can extend across this cut. All later lifts and attacks are hidden. Labels require a contact to survive the bass change by 90 ms, with a lower bound of 80 ms in short windows. Omit ambiguous overhangs. A second contact counts separately, even if the pitch matches. During performance a free key must be in the proposed next grip. The learned subset is marginalized over ineligible keys. It can never override obligatory preparations, alter a moving gesture directly or require an impossible fingering.

The recent model sees the last 1.6 seconds and up to two immediately preceding resolved joins. The full model adds up to eight older joins within thirty bass events with at least two intervening events. Its interactions model whether the hand divides into continuing and lifting fingers. A second pass verifies the proposed change against the required next entry. The sampling budget, placement of attacks, physical checks and other learned models stay fixed.

## Evidence and limits

Training on works 1–3 used 105 takes, 3,454 joins and 5,556 candidate keys. Work 4 selected regularization. Work 5 contributed 1,822 joins in 35 takes. All five works share the same seven musicians and earlier studies have encountered these works. Weight each musician equally, then each work, then each take. The [measurements](measurements.json) include all player reversals and refits omitting one musician at a time.

| Model | Mean negative log probability of the observed subset | Mean Brier loss per key within joins |
|---|---:|---:|
| Score and clock | 0.804 | 0.2052 |
| Current grip | 0.811 | 0.2077 |
| Recent | 0.791 | 0.1994 |
| Independent keys with all history | 0.890 | 0.1951 |
| Whole grip with all history | 0.778 | 0.1952 |
| Displaced older history | 0.819 | 0.2081 |

Five players benefited from older observations and two lost. Among joins with multiple candidates, musicians kept some keys and lifted others about 16% of the time. The joint model predicted 16% and the independent model 41%. On the relatively rare occasions when a split actually occurred, the independent model gave the observed subset more probability. The most likely subset was correct on 68.2% of joins, slightly below the 68.4% recent-only rate.

In the first playback experiment the hand solver could still move a release after the model had observed it. That experiment failed. The revised implementation reads the corrected hand and refuses a free change that interferes with the next required entry. A second 69-case bank with fresh seeds completed all 552 attempts across eight settings. All 1,442 instrumented decisions replayed from MIDI. Removing older observations changed attacked notes or their placing in 13 of 69 performances. Twelve had a matching earlier prefix with the first differing lift preceding a changed attack.

**Held.** Against the chain reference, scalar runs increased from 572 to 600. Attacks under 60 ms followed by more than 100 ms in the inferred line increased from 47 to 50. The screen for isolated groups of five evenly spaced touches rose from one to four. Recognition of the line is imperfect. Keep these player-level regressions separate from the supervised prediction result.
