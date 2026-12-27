# R097 · Does the request reach the hands?

The ordinary R095 player gave **identical MIDI for 143 of 144 matched sets**. The only change was a 4/4 organ example. At the sixth approach the chaconne omitted a five-attack figure heard in the three other readings. All 864 pairwise comparisons preserved the bass contacts and the actual clock. A change in the title alone did little here.

[Questions](PLAN.md) · [Ordinary requests](../round095/cross95.py) · [Contact comparison](style095.json) · [Placement trace](trace095.json)

The same four styles — air, chaconne, passacaille, sicilienne — were requested over the same ground under four keys, six meters and six settings per key and meter. Each group shared its tempo, bass, registration, school, seed, repeats and finish. The trace replays one air per group and the other three options whenever the general continuo school is selected. Each output must match the archived MIDI. The trace records the final tilt and selected head in the shared controller, including attempts the physical solver ultimately discarded.

Across the 144 air readings, the hand had 1,824 positions. Of these, 1,035 used the base choice and 533 played a division. Only 45 base choices put down exactly three unsupported fresh upper keys of the eligible kinds. The ordinary placement term was active at 128 different positions in 24 readings, with 114 such positions in the accepted logs. Its 1,629 calls include retries. Counting a physical retry as an additional opportunity would overstate coverage. In all 24 readings the call trace changed with the name. There is no passacaille coefficient in the inherited positions table. It can still differ from air because the latter has a coefficient. The fitted result for the final notes is much weaker than the internal differences suggest.

The purpose of the next [two-staff study](../round098/PLAN.md) is to learn how a free upper hand shares a pulse with the bass. Earlier [title experiments](../round050/README.md) and [metrical tests](../round056/dance/README.md) preclude simply forcing a different attack on every second beat.

~~~sh
.venv/bin/python -IB pretrain/round097/compare97.py 095
.venv/bin/python -IB pretrain/round097/trace97.py 095
~~~
