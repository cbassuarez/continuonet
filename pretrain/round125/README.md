# R125 · Both hands available to the section

[Plan](PLAN.md) · [Source changes](build.py) · [Outcomes](sections.json) · [Finger changes](hands.json) · [Candidate](candidate.json)

An acoustic renewal reserves the host during melodic projection. R122 also put it on the omission list and kept it there until commitment. The earlier search for a passage of arpeggiando therefore lost the position even when the fingers would have been available. Now only real omissions, quiet readings and probes withhold the initial offer. A chosen section still owns its performance.

| Reader | Roll offers | Played | Across a join | Consecutive divisions in 34 selected readings |
|---|---:|---:|---:|---:|
| R121 | 119 | 72 | 19 | 11 |
| R122 | 86 | 49 | 11 | 18 |
| R123 | 89 | 52 | 10 | 20 |
| R125 | 119 | 72 | 19 | 19 |

All 364 section requests and all 274 division requests played in each reader. R125 matches the individual R121 offers, accepted types and joins. Its MIDI differs on 141 of those 364 requests. One of the selected division pairs from R123 is lost. The other panels still reach consecutive divisions in 52 of 64, 16 of 96 and 23 of 80 readings. These sets overlap in design. No inference about a historical frequency is intended.

R125 retains all 120 matched R119 dance examples. The 38 open-value trials used 2,738 contacts with the same written figures and cadences. The five Ds still repeat a circuit and the lighter two intensities coincide too much. The next question is the timing and grouping of the plucks. [R124](../round124/README.md) limits use of the fit to rhythm within an active pulse.

## Reproduce locally

Use the single-threaded repository Python with `-IB`. Keep all pinned source archives in `local/`. Run each reader's `build.py` in ascending order. R124 is a separate training experiment. For 121, 122, 123 and 125 run the R078 regression and accepted tests, R119 native panel and both controls commands, and R120 panel and hands, including the hands comparison from 119. R123 and R125 also use R095 cross and R119 compare. Repeat R106 sections on dev, fresh, draw and off, and R113 capture on selected, conditioned, new and levels. Run R106 history except on the failed R122 control, R121 returns on 121 with, without and replay, then R121 compare for each version. Run R123 retry on 123 and 125.

Use the R119 listening procedure for R122 with 119 as reference and port 8836. With these local logs and the original R122 study import, run `pretrain/round125/verify125.py` to reseal in a temporary directory, check joins and roll decisions, compare the withdrawn retry order, and reconcile the six R122 takes. No change to the public site or its model.
