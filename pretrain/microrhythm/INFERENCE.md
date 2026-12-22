# MR01 · attack placement study

Use Python 3.14 with NumPy 2.4.2. The model remains experimental. Run from the extracted engine directory. Each process uses one setting for the entire performance. The default is the reference. The other options are `pairs` and `ornaments`. The pair treatment uses the selected unequal mode, a four-quarter bar, and a known next attack. The ornament treatment redistributes the available span of selected neighbor figures in the right hand. Selection of the notes and length precedes redistribution. Existing keybed and hand checks still run. Downstream decisions can change if these checks reject a trial.

~~~python
from pathlib import Path
import adapter, reader, assess10
adapter.ARM = 'ornaments'
piece = reader.chains(
    'C3:53*4 | A2:6*4 | F2:53*4 | G2:4-3*4', key='C', meter=4,
    instrument='harpsichord', passes=3, finish='C3:53*4',
    seed=122201, bpm=88, timing='inegal', rh_options={'school':'couperin'})
Path('example.mid').write_bytes(assess10.encode(piece))
~~~

The separate `micro` module supports known planned gestures. Durations are seconds and pitches use MIDI numbers. A pivot means that the principal changes neighbors. Irregular attacks do not establish an ornament name. For the mean shape omit the random generator when calling `shape`.

~~~python
import micro, numpy as np
model = micro.read()
keys = [60,62,60,62,60,59,60,59,60]
print(micro.redistribute(model, keys, [.135]*8, np.random.default_rng(122201)))
print(micro.split(model, 1, 0, 96, [60,62,64]))
print(micro.split(model, .5, 0, 96, [60,62,64]))
~~~

The source data and sample bank are unnecessary for MIDI. Keep the original credits in SOURCES.md, the separate source ledgers, and the study notes with the weights. ACoRD adaptations retain CC BY-NC-SA 4.0. No recordings are bundled. Moelants (2011) supplies digitized marginal means for eight harpsichordists. The smaller-pair and three-note fits use ACoRD key observations. The longer fit and residual curves use the acoustic sources listed in corpus14 and corpus15. Extraction, gap normalization, fitting, sampling and the studies are new modifications. See SURVEY.md and the study report for the separation of these sources.
