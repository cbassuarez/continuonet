# R118 · A previous pulse predicts how the hand enters

[Predeclared test](PLAN.md) · [Movement credits](../round056/dance/editions.json) · [Anonymous counts](counts.json) · [Work-level losses](evaluation.json)

At each pulse ask which upper keys come in together and whether there is still a finger down. A fresh chord, a single attack under continuing sound, one key in empty space, and no attack make four outcomes. In a separate task ask when the attacks arrive. The two outcomes need separate tests because, for example, a simultaneous chord and a single note can occupy the same time.

The previous pulse improved prediction of the first contact on **all 14 keyboard or proxy movements** in the ledger. It also improved the mean loss for rhythm within all four title groups, marginally on the two siciliennes. Conditioning more strongly on a name failed the predeclared comparison in both meters. In particular, the two passacailles are an organ score and a sparse reduction. Transferring the shape of one to the other makes things worse.

| Keyboard task | Title | Pulses | Marginal | With position and previous outcome | Extra weight for name | Other name |
|---|---|---:|---:|---:|---:|---:|
| First contact | Chaconne | 2,280 | 1.328 | .972 | .971 | .996 |
| First contact | Passacaille | 993 | 1.798 | 1.193 | 1.306 | 1.141 |
| First contact | Sicilienne | 186 | .318 | .249 | .261 | .248 |
| First contact | Gigue | 1,292 | .639 | .517 | .511 | .543 |
| Rhythm | Chaconne | 2,280 | 1.768 | 1.391 | 1.338 | 1.515 |
| Rhythm | Passacaille | 993 | 2.119 | 1.428 | 1.651 | 1.318 |
| Rhythm | Sicilienne | 186 | 1.025 | 1.023 | 1.145 | .953 |
| Rhythm | Gigue | 1,292 | .841 | .818 | .833 | .820 |

Loss in nats, lower is better. Counts are raw. We average held work losses within composers, then composers within title. Hold out a composer in 3/4 and one piece at a time in the 6/8 Bach group. The latter shares an uploader across all five gigues. Controls include ignoring names even for balancing, retaining only the first instance of each transition by work, and Brier scores. In 6/8 only six keyboard sicilienne pulses had just an initial and a second attack. They cannot support a unique division rule. The remaining 24 movements supply a separate rhythm comparison. Its 3/4 passacaille has no other composer with the same title in training. The 12/8 first parts help predict rhythm from the last pulse, with no reliable advantage for the right name.

The [portable table](pulse118.json) has 310 probability entries in 60 normalized rows. Each training label has equal weight in the pool. The reader never selects a table by title. A previous class of −1 means the history is unavailable. We retain the previous class and pulse location with weights estimated on each complete keyboard panel. At each level, six equivalent observations smooth toward the less specific distribution. At the root use one count per outcome. Round each probability to units of 1/65,535. Title-specific tests, the two-attack test and first-part material stay offline. The counts use the same editions as R056, with different coverage and questions. This says nothing about the identity of a finger in the score.

Run `observe118.py`, `fit118.py`, and `export118.py` in order with the repository Python and `-IB`. Only the first needs the local PDMX archive. Fingerings, pressure, audio and the player's proposed notes cannot be recovered from these counts.
