# ContinuoNet R053 · Private integration candidate

Run Python from this extracted directory with NumPy installed. The site uses this same player and an external request adapter.

~~~python
import reader
piece = reader.chains(text='C3 A2 D3 | E3:6 F3 G2', key='C', meter='3/4',
                      instrument='harpsichord', school='continuo', timing='micro',
                      seed=50102, bpm=80, passes=2, finish='C3*3')
midi = reader.verified53(piece)
performance = reader.performance(piece)
~~~

The authoritative file inventory is in r053/manifest.json. The inherited checkpoint.json and the earlier guide below describe historical components. The ordinary reader integrates the measured handoff, preparation, meter, finish, rising touch and returning-ground checks. Explicit studies remain research controls. No separate UI policy is needed.

Keep this package private. Preserve the earlier credits, license terms and private-release notice below. See SOURCES.md, mr06/MR06-SOURCES.md and ACoRD-LICENSE.txt. The additional r053/editions.json and r053/pulses.json identify written source editions and movement groups for the R025 and R033 rhythm studies. ACoRD-derived activity and spread measurements, written positional counts, and synthetic hand examples are different forms of evidence. The accompanying keyboard audio is part of the local site and is separate from this archive.

---

