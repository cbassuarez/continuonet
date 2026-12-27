# R117 · Return a free finger when a common key has died away

[Play the five Ds](http://127.0.0.1:8834/listen/source-r117-pedal) · [Harpsichord](../../local/round117/continuonet-r117-pedal-full.wav) · [Policy](renew117.py) · [Earlier trial](../round116/README.md)

The reported moderate reading at 58, seed 71111, originally held three keys on top through five Ds. With no new pluck the upper sound disappeared. A key can now lift and return with a second finger while a third stays down. The [sample measurements](../round116/decay.json) tell us when to consider it. The [choice of fingers](PLAN.md) is a playing rule. The statistical trial failed its comparison and supplied no weights.

The longest wait for an upper attack including the end of the pedal fell from 21.39 to 4.35 seconds. From second 11 to 20.646, before the old release, the site sampler's isolated right hand changed from silence to .0272 RMS. All four returns were pairs of notes. Seb's listening report still finds the line much too plain. A working retake is only a baseline for sustained figuration.

| Reach of the rule | Requests | MIDI changed | Seconds with no direct pluck left before → after |
|---|---:|---:|---:|
| Reported moderate | 1 | 1 | 14.29 → .07 |
| Long exercises at three settings | 18 | 13 | 104.36 → 6.36 |
| Open continuations | 6 | 4 | 25.36 → 1.89 |
| Separate harpsichord challenges | 48 | 24 | 227.82 → 47.93 |
| Separate organ controls | 24 | 0 | Inapplicable |

The time totals count uncovered intervals in the union of directly struck upper samples, cut at each release. Room tails and release noise are separate. Counting the last 30 dB threshold instead, the 48 challenges give 413.75 → 295.76 s. The physical rule still leaves holes. See [how the limits changed](EXTENSION.md). One open trial still waited 8.37 s. A long written value alone cannot trigger the rule.

All 132 requests played in both readers. All retained their bass and cadence signatures. Of 60 development cases, 23 changed. The short fast notes, explicit changes of harmony, ties and organ controls were identical. Early quick and medium test fixtures accidentally treated each note as a separate bar. Grouping them in whole measures restored agreement with the site. Both arms were measured again. The [projection audit](project.json) preserves the rest and bare bass and checks 16 forced withdrawals. The 400 general requests and 185 native and 220 bridge controls match R115. The [saved links](routes.json) and [four fresh requests](fresh.json) include 22 isolated new keys confirmed in the sampler. No production change or listening approval.

Run `.venv/bin/python -IB pretrain/round117/verify117.py` to rebuild and check the saved results. Fresh measurement uses `pedals117.py`, `challenge117.py` and `takes117.py` separately with 115 and 117, then `project117.py` and the usual site codec, route and playback checks. The earlier input is a diagnostic reduction only.
