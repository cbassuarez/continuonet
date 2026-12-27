# When an explicit figure changes at the bar

[Plan](PLAN.md) · [Exercises and assertions](test.py) · [Every attempt](results.json)

The player delivered three of 36 requested repetitions and one of 36 requested neighbors. These are six lines on two keyboards at three seeds each, with 36 plain controls. The gestures played on two lines, one moving from 53 to 6 and one between sixths. This is a demanding directed test of availability. An automatic frequency cannot be read from it.

| Outcome | Attempts |
|---|---:|
| Both sides physically played | 4 |
| No eligible starting pair | 4 |
| No verified two-sided proposal | 59 |
| Would replace a bound destination | 4 |
| Would displace notes from the figure | 1 |

Every decline preserved the ordinary MIDI and complete finger record. The two-sided test checks the same rank and register in both grips, the lift and reset or actual sustained auxiliary, new bass and returned key. Most failures lack a complete proposal. That includes unavailable entries, protected fingers, ongoing counterpoint and rejected local grips. These data do not separate those causes. Widening eligibility should start with the [actual recorded timing screen](../bar/README.md) and a review of voice ownership in those 59 refusals.

The separate seed 55104 control delivered both gestures. Omitting either slot, disabling ornaments, or cutting the performance at that bass delivered neither and preserved both hands. Requesting three events for a two-figure link raised the expected error. The positive control is selected for listening. It is excluded from the six-line count.

Run `.venv/bin/python -IB pretrain/round055/figures/test.py local/round055/player-f064816d40a2`.
