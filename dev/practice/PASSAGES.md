# Playing through a long bass note

[Open the five Ds](http://127.0.0.1:8855/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71111&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian&e=1&c=italian&t=micro) on the local R115 trial. Seed 71111, D minor, common time, 58 bpm, Italian air. The first bar begins the same way in both versions. Listen for the answers to the next two Ds, a lower part moving under held fingers in bar four and an upper part on the way out. The second example is [a changing bass with a double whole F](http://127.0.0.1:8855/labs/continuonet/?seed=71128#k=C&m=4%2F4&n=1&s=71128&b=C3*4+%7C+G2%3A6*2+A2*2+%7C+F3%3A53*8+%7C+D3%3A6*4+%7C+G2%3A7*2+C3*2+%7C+A2*4+%7C+G2%3A4-3*4+%7C+C3*4&i=harpsichord&q=46&g=air&r=italian&e=1&c=italian&t=micro). A large pitch change in the bass and a long wait for the next bass are distinct conditions.

| Opening | Earlier right-hand attacks | Trial | Trial starts in the comparison |
| --- | --- | --- | --- |
| Five Ds, florid | 12, 2, 2, 6, 2 | 12, 13, 20, 17, 22 | [23.78 s](../../local/instrument_practice/4e5588c0207f/pair-pedal-100.wav) |
| [Five Ds, .75](http://127.0.0.1:8855/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71111&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian&e=0.75&c=italian&t=micro) | 3, 2, 2, 6, 2 | 12, 10, 10, 15, 22 | [23.77 s](../../local/instrument_practice/4e5588c0207f/pair-pedal-75.wav) |
| [Five Ds, .5](http://127.0.0.1:8855/labs/continuonet/?seed=71111#k=Dm&m=4%2F4&n=1&s=71111&b=D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+D3*4+%7C+C3*2+Bb2%3A5-6*2+%7C+A2%3A%23*2+B2%3A6*2+%7C+C3*2+G2*1+A2%3A%23*1+%7C+Bb2*4+%7C+Bb2*2+A2%3A%23*2+%7C+G2*2+A2%3A4-%23*2+%7C+D3*4&i=harpsichord&q=58&g=air&r=italian&e=0.5&c=italian&t=micro) | 3, 2, 2, 6, 2 | 12, 10, 2, 8, 17 | [Trial alone](../../local/instrument_practice/4e5588c0207f/passage-pedal-50.wav) |
| F3, eight quarters at 46 bpm | 2 simultaneous | 42 separate | [14.18 s](../../local/instrument_practice/4e5588c0207f/pair-changing-100-71128.wav) |

The F3 example uses seed 71128. At 71111 both florid readings already have 13 right-hand attacks on this F. Both keyboard studies have one left-hand attack per measured bass event. This trial uses the [existing harmonic plan](TRIAL115.md), frees its internal light positions for ordinary reading, and adds the [new passaggi](../../pretrain/instrument_practice/PASSAGGI.md). The portable test below isolates the latter change.

[Browser verification](passage_listen.mjs) uses Play, original URL inputs, stock samples and the existing practice room. Every scheduled key and endpoint agrees with the native reading. Each WAV replays the measured opening through Web Audio with natural release tails. No soloist is mixed in. [Comparison preparation](passage_compare.py) uses the same score, seed, configuration, sample bank and audio code within each pair. The earlier performance comes first. Static gain on the louder excerpt matches integrated loudness across the cuts. The long-F cut includes the lead-in and arrival. The two F notes alone differ in average energy because of the long decay in the control. Keep the unscaled originals for tone and balance.

## Portable test on R117

Both columns use the sealed ec6459ab87dc reader without the practice harmony planner. Each level includes seeds 71111, 71107, 71128, 42017. Count step runs of four or more linked single attacks with at least three different keys, no leap over two semitones, up to 0.6 quarters and 60–750 ms apart. The connected-line test allows a leap of five semitones. A chord or a long rest breaks the line. Gaps measure time between right-hand attacks including window edges, even while another key is held.

| Five-D measure across four takes | Earlier | Trial |
| --- | ---: | ---: |
| Step runs at .5 / .75 / 1 | 3 / 5 / 8 | 21 / 21 / 29 |
| Notes in those runs | 20 / 31 / 51 | 123 / 147 / 209 |
| Median largest gap in seconds | 5.30 / 6.85 / 6.24 | 2.67 / 1.79 / 1.31 |
| Worst individual gap in seconds | 8.30 / 8.05 / 7.46 | 5.39 / 2.11 / 1.80 |

The separate F3 contains a connected line in 12 of 12 trial readings, up from 1. The full changing-bass window still has a 5.28 s median maximum gap at full ornamentation. Some later notes stay quiet on approach to the cadence. R117 plus the proposal passed 3,119 finger assignments, including 22 transfers, and 180 figure checks across the 24 readings. The practice player passed 3,036 assignments, including 27 transfers, and the same literal figure checks. All played the requested seeds. Left-hand pitches, onset ticks and tracks agree within the measured windows. Release and clock times can change.

**Variety and breathing.** The [shape check](passage_shapes.py) found two adjacent qualifying lines in 38 of 48 possible bar pairs in the portable trial. Of the 38 pairs, 4 repeated the opening three signed intervals, 11 repeated the first three inter-onset durations rounded to 120 ticks and 2 repeated both. In the earlier even subdivision trial, 25 of 38 repeated the rhythm. In the two halves of the long F, rhythmic matches fell from 8 of 9 comparable pairs to 2 of 9. There are still many immediate reversals, 194 of 601 linked triples on the five Ds. Just 3 of 777 within-bar single-attack transitions had release gaps over 180 ms. Held support accounts for much of the space. A busy reading may still crowd a real soloist.

**Generalization.** Eight additional fresh draws were saved before comparison. On the five Ds, median attack count rose from 32.5 to 88, and median maximum gap fell from 3.411 to 1.472 s. On the long F, median attacks rose from 2.5 to 26 and maximum gaps fell from 9.957 to 2.198 s. Six of eight F notes gained connected lines. Two still lacked one. Removing interval history changed all 16 right-hand schedules in the measured windows. Dropping phase while retaining meter changed 3 of 16. Differences establish that the fit can reach performance. They cannot establish preference. See [the recorded draws and interventions](../../local/instrument_practice/passage_effects.json).

**Controls.** Eighteen [further pairs](passage_controls.py) passed. Seven protected readings kept their complete MIDI digests, including explicit light, ornament amounts 0 and .25, short notes and fast halves. A 16-quarter G before an authentic cadence moved from 3 to 56 right-hand attacks on harpsichord and 3 to 43 on organ at full ornamentation. The written suspension got no connected run. A triple-meter sixth with 37 attacks kept that count. At .5 one repeated minor tonic still left a gap over seven seconds. The additional [join checks](passage_joins.py) preserve the output exactly for silence, bare bass, light, dance, viol and zero.

**Returns.** At a fixed seed and a key close the practice mount correctly remembered 0, 1, 2 and 3 prior statements. Passes two and three were identical. A [separate native test](passage_return.py) consults already issued contacts at the same score position. It sets aside a close repeat only when other candidates remain. Four distinct statements passed the complete combined hand check with 551 contacts, three 48 ms pauses and identical replay. This last intervention is outside the pinned module and the listening server.

## Reproduce

Run at the checkout root with the sealed readers, verified recordings, sibling site and original control captures available. The browser checks run one at a time on muted headless Chrome. Raw local report names use the prefix `local/instrument_practice/passage_`. Session names can change with the enclosing checkout. For fresh captures substitute the two session folder names printed by the browser script.

~~~
.venv/bin/python -IB pretrain/instrument_practice/fit_passaggi.py
.venv/bin/python -IB dev/practice/passage_audit.py --vanilla 117 --label r117
.venv/bin/python -IB dev/practice/passage_audit.py --vanilla 117 --passaggi --against r117 --label contour6
.venv/bin/python -IB dev/practice/passage_controls.py
.venv/bin/python -IB dev/practice/passage_effects.py
export CONTINUONET_ROUND=115
CONTINUONET_PASSAGGI=0 .venv/bin/python -IB dev/practice/passage_audit.py --label r115
export CONTINUONET_PASSAGGI=1
.venv/bin/python -IB dev/practice/passage_audit.py --against r115 --label practice6
.venv/bin/python -IB dev/practice/passage_shapes.py r117 contour6 r115 practice6
.venv/bin/python -IB dev/practice/passage_joins.py
.venv/bin/python -IB dev/practice/passage_return.py
.venv/bin/python -IB dev/practice/preview.py --port 8855
~~~

In a second terminal use the unflagged R115 control on port 8853. The single extra control command refuses to replace an existing 71128 capture. Use it once on a fresh control.

~~~
node dev/practice/passage_listen.mjs 8853 passage_r115.json
node dev/practice/passage_listen.mjs 8853 passage_r115.json --only-changing-71128
node dev/practice/passage_listen.mjs 8855 passage_practice6.json
.venv/bin/python -IB dev/practice/passage_compare.py 267186624096 4e5588c0207f
~~~
