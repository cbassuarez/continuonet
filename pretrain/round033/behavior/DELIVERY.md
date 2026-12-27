# R033 pulse delivery

**All 159 requests passed on player 646faf48671a.** The [final measurement](sealed.json) matches the [pre-repair measurement](before.json) on every fixed case, including all MIDI digests, assignments, retained proposals and clocks. This was a fresh [diagnostic panel](SEALED.md) on generated exercises, separate from both the recognition panel and the [older cadence failures](LIFTS.md).

| Comparison | Pairs | Changed schedules |
|---|---:|---:|
| Full vs signed-byte coefficients | 52 | 0 |
| Same title-free pulse model with two recognized names | 26 | 0 |
| Ornament off vs ordinary neutral reading with ornaments off | 18 | 0 |
| Two dance names on matched harpsichord grids, full coefficients | 12 | 12 |
| Two dance names on matched organ grids, full coefficients | 3 | 2 |

The four harpsichord practices each changed in all three meters. They shared the same seed 33201. The organ used seed 33202 with continuo. Its 3/4 names produced identical performances. Changing only the name changed every 6/8 and 12/8 pair. These few common draws cannot establish a recognition rate. All 14 grid changes shifted the adaptive clock, one changed left-hand ticks and 11 changed the complete right-hand pitch/release multiset. The two requests can diverge later even though each local spread keeps the proposed pitches and releases.

The test checked sealed evidence, decoded MIDI, key coverage, finger assignment, physical ledger, prior pulse grouping and reconstruction of the forecast and draws. Of 192 logged offers, 170 moved attacks, 22 left the proposed grip compact and 122 used three separated entries. All matched the final keys exactly. No offer touched a masked slot or a protected group. These counts represent the retained logs only. All 144 offers on the primary grounds came from early long chords. The partial light controls included six later offers. The 18 partial light runs masked 108 repeated slots. Every 4–3 control preserved a single prepared fourth through its exact resolution tick and struck the third there. Other upper contacts around that motion could differ. All 12 retained-seventh controls passed the native join check, including the sustained G across the A-flat to G bass and the requested B natural or B flat.

## A boundary where quantization changes the attack

The stress test picked the **first** different sampled opening phase starting at seed 33204, using probabilities alone. Seed 33415 placed the third upper key at tick 240 in the full model and tick 480 in the compact one, starting the first two keys together. Both readings passed. The left hand and pitch/release multiset matched, with a later clock difference. This selected pair is excluded from the table.

~~~python
q = dict(text='F3*3 | A2*2 D3 | E3:6 F3*2 | D3*2 G2', finish='C3*3',
         passes=2, key='C', meter='3/4', bpm=73, seed=33415, style='chaconne',
         school='continuo', instrument='harpsichord')
a = reader.chains(**q, upper='dance')
b = reader.chains(**q, upper='dance8')
~~~

Under identical uniform draws, the maximum chance of a different phase was .6091% across 78 meter, pulse, previous-count and name combinations. Including the raw conditional third decision raised the maximum to .6794%. This uses the overlap of the two cumulative probability intervals for each phase, then multiplies each overlap by the chance that the two third-entry draws agree. These are pre-projection model decisions. A physical veto or downstream change can alter the resulting schedule.

## Reproduce in separate processes

The [driver](sealed.py) and [comparison](sealed_report.py) pin both local zip files, manifests and extracted files. Run from the checkout. Omit the first two commands to test just the final player. Repair comparison is included when the earlier private log is present.

~~~sh
.venv/bin/python -IB pretrain/round033/behavior/sealed.py --before
.venv/bin/python -IB pretrain/round033/behavior/sealed_report.py --before
.venv/bin/python -IB pretrain/round033/behavior/sealed.py
.venv/bin/python -IB pretrain/round033/behavior/sealed_report.py
~~~
