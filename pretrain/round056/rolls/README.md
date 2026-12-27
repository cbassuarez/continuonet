# Leaving a broken chord

**Keep automatic placement unchanged.** No immediate transition between a broken and a compact three-key quarter qualified in either direction. The wider test asks whether another quarter of broken chords follows. Knowing how long the figure had run and where the last note landed failed to improve on shuffling that information within works.

[Locked plan](PLAN.md) · [Grouped results, calibration and failed comparisons](results.json) · [Earlier rhythm law](../../round054/rhythm/README.md)

## Available decisions

| Partition | Editions / allocated groups | Broken quarters | Compact quarters | Eligible successors / groups | Continued / exited | Groups showing both |
|---|---:|---:|---:|---:|---:|---:|
| Fit | 103 / 92 | 839 | 26 | 657 / 42 | 221 / 436 | 29 |
| Other catalogue groups | 18 / 18 | 135 | 16 | 81 / 6 | 40 / 41 | 3 |
| Other composers | 36 / 4 | 31 | 43 | 24 / 2 | 10 / 14 | 2 |

The same 157 previously screened PDMX editions in 114 catalogue groups as R054 parsed successfully. Of 50 contributing groups, training has 39 Bach and three Scarlatti. The catalogue test has six Bach groups, the external test one Buxtehude group and one Rameau suite group. Written staves give no performance attribution. Repeated cells, editions and movements within a group do not supply independent works. Retain the earlier [edition and license exclusions](../../round026/banks/README.md). All editions declare CC0 or public-domain status in that ledger. All have prior research exposure.

For the upper staff compare four isolated even sixteenths on three keys with a single simultaneous quarter-long grip under the same pitch constraints. Drop whole measures with an upper arpeggio sign. Require a fresh, complete, clean quarter on each side and no section break. Other occupied textures include melodies, polyphony and differently subdivided figures. All observed exits fell in that broad category. Of 271 continuations, 213 changed the upper pitch-class set, split 170, 39 and four. Every strict held comparison with compact grips lacks negatives. A printed chord, rolled execution, and a written passage of broken chords require distinct evidence.

## Transfer of continuation probability

Mean binary log loss in nats, equally weighted across contributing groups. Lower is better. Age and contour each augment the meter and lower-staff baseline. Full adds both. Shuffle gives mean losses from 32 fits with age and contour reassigned together within each training work.

| Evaluation | Pooled | Meter and bass | Age | Contour | Full | Shuffle |
|---|---:|---:|---:|---:|---:|---:|
| Catalogue | .541 | **.477** | .491 | .490 | .503 | .490 |
| Catalogue groups with both outcomes | .806 | **.708** | .770 | .754 | .815 | .799 |
| External | **.848** | .952 | .949 | .936 | .943 | .909 |
| Catalogue after two or more broken quarters | .734 | **.648** | .706 | .696 | .769 | .689 |
| External after two or more | 1.000 | 1.182 | 1.146 | 1.165 | 1.147 | **.970** |

The full estimate lost to meter and bass in all three mixed catalogue groups. It won against that baseline in both external groups while losing to the shuffle in both. Brier scores for full versus shuffle were .168 versus .161 and .349 versus .334. The model predicted 24.3% versus 23.2% observed under equal catalogue-group weights. External continuation was substantially underpredicted at 27.6% versus 50.0%. This is too little evidence for a Rameau-specific conclusion. The previous R054 result concerns rank order conditional on continued movement. A placement study needs independent examples where a comparable harmony admits both a compact and a broken realization.

## Reproduce

Run from the repository root. The [collector](extract.py) verifies the earlier selection, source checksums and existing local archive, retaining only work-level counts of indicator combinations under ignored `local/round056/rolls`. The [fit](fit.py) never reads held labels for estimation. The [checks](check.py) use constructed boundaries and the frozen counts. No musical source, player or UI changes.

~~~sh
D=pretrain/round056/rolls
.venv/bin/python -IB "$D/extract.py"
.venv/bin/python -IB "$D/fit.py"
.venv/bin/python -IB "$D/check.py"
~~~
