# The next attack over one bass

There is too little evidence to train a choice about compact returns in long arpeggiando passages here. [Plan](PLAN.md) · [Extraction](collect.py) · [Inventory](inventory.json).

The pinned ACoRD bank supplies 16,122 verified bass spans from 175 performances by seven players on five works. Count upper keys pressed together within 24 ms, allowing a total reach of an octave and requiring at least 32 ms with all keys physically down. The width of this window is an analytical definition. Already depressed partners do not count as fresh attacks. The first column below includes all clear first groups, even on divided bass figures. The others require one undivided bass figure, no intervening attacks and successive fresh upper groups 77–236 ms apart. The last column further limits the gap to 145 ms.

| Work | Joined / first | Joined / next | On runs of four or more groups | Fast and on such runs |
|---|---:|---:|---:|---:|
| 001–003 | 2,035 / 4,160 | 39 / 1,155 | 4 / 149 | 4 / 107 |
| 004 | 636 / 1,620 | 27 / 796 | 4 / 198 | 4 / 150 |
| 005 | 854 / 2,093 | 31 / 703 | 1 / 64 | 1 / 41 |

The four training positives in long runs come from two players. Three persist at a 12 ms definition. Even at 36 ms, five positives come from only two players. The principal training count is also short of 60. No logit or prevalence transfer from this material. It supports keeping attack at a change of bass separate from attack over a continuing bass. The contrasts are descriptive and conditional on finding valid groups. Many of the latter can be melody, ornament, or a spread of a single grip. None are labeled as a particular historical technique.

Run `.venv/bin/python -IB pretrain/round062/contacts/collect.py` from the root using the existing local research bank. Contact data stay in memory.
