# A finger change within a bow

In the [long-note exercise](BOW_RHYTHM.md), the new E arrives near the end of the first long C. A later B on the G course sticks out even more. The latter turn was already present before the timing change. I wanted the bass to keep the energy of the stroke across the two changes of finger.

The G and B were recorded separately. Both were marked mezzo forte. The recorded B has more high-frequency energy. The first 40–80 ms of the B sounded 4.38 dB louder than the preceding 80 ms of the G in the stereo render. The old sampler brought in the new recording at a fully sustained point in the loop. It already made a short fade and damped the previous contact. A second difference comes from calibrating the sustained level over a much longer interval.

## Intervention

The [recorded slur trial](../../dev/practice/bow_slur.js) compares the departing sound over its last 80 ms to the incoming loop from 30 to 140 ms after contact. It shortens that window for a short note. It follows the sampler's register, playback rate, level, loop and two release curves. The estimate uses every third sample of the decoded recording. It leaves out other strings, the room and the previous entry adjustment.

Allow a 1.25 dB rise plus any deliberate increase in dynamic layer. Trim an excessive rise by at most 3 dB. Start the normal attack ramp toward that adjusted level. Ease back to the intended level from 45 ms until 245 ms at the latest, before the scheduled release. These are listening choices. No gain table was learned from the comparison.

Require an actual change of key on the same course and bow direction, the slur flag and no more than 35 ms off the string. Require at least 150 ms on the prior sound and 160 ms on the incoming one. A rejoining upper note after a long silence retains its former attack. A different bus or player starts without this history.

The recorded material remains Kristina Wolfe's [Orchidea bass viol](viol_bank.md) and [identified fingerboard strokes](TASTO.md). The same [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) credits and notices apply. The experiment changes gain automation only. It neither creates additional recorded transitions nor identifies bow direction from the recordings.

## What changed

The [paired player test](../../dev/practice/bow_length.mjs) compares the new bowing on 8859 with the same notes on 8857. Play, the saved take, sampler files, hand, pitches, timings and harmonic proposal all matched. In 4/4 the sampler first changed the stereo signal at 6.807 seconds. The first 40–80 ms of each of the four legato arrivals changed by −0.51, −0.04, −0.86 and −0.78 dB respectively. The B is still quite bright. It enters 3.52 dB above the preceding G over that measurement window. I hear a much clearer change from adding the finger movement than from softening it.

In 6/8 the rejoining E on the upper course followed 441 ms of silence on that string. It has the same key as the previous contact. The [stereo comparison](../../local/instrument_practice/bow_slur/report.json) stayed within one step of 16-bit PCM at every sample, with a residual of −133.06 dBFS. Rerendering the unchanged control gave −128.12 dBFS. The corresponding dry comparisons measured −139.26 and −147.04 dBFS. The offline browser output showed small rounding differences even on repeated renders of the same sampler.

The [full-contact panel](../../dev/practice/slur_panel.mjs) plays each course separately in OfflineAudioContext at 44.1 kHz. Seventeen complete forms at seed 71102, five intensities of a stepwise study and the two long-note exercises supplied 1,880 contacts. The panel excludes the initial contact on each course and pairs too short to measure. It compares the dry RMS window used by the rule with the preceding 80 ms ending at the old note's release.

| Measured finger changes | Count | Adjusted | Above +3 dB before | After | Below −3 dB before | After |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 181 | 108 | 52 | 20 | 2 | 2 |
| Complete forms only | 142 | 88 | 47 | 17 | 1 | 1 |

All 1,585 other entry levels stayed within 0.001 dB. The largest remaining rise was in the Bourrée at 58.571 seconds. A short G on the fifth course was still quiet when the B came in. The difference dropped from 10.09 to 8.10 dB. Nine of the 20 remaining large rises started on this low G. A large trim could simply move the accent to the end of the short arrival as the unmodified release comes back in. Keep the current ceiling for the next test.

### Fresh readings

Freeze both samplers. Repeat the 17 entire forms at 71107, 71128 and 42017 without reselecting gestures. Check the same entry windows, release levels and control contacts. Report the number of jumps above +3 dB and dips below −3 dB at each seed, along with changes that made the absolute difference worse by more than 0.1 dB. Keep failures in the report. These are new draws on familiar music. The diagnostic window measures the same effect that the correction explicitly targets. It cannot establish a listener's preference.

| Seed | Readings | Changes measured | Adjusted | Above +3 dB before | After | Below −3 dB before | After |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 71107 | 17 | 139 | 82 | 40 | 15 | 0 | 0 |
| 71128 | 16 | 106 | 73 | 35 | 16 | 1 | 1 |
| 42017 | 17 | 148 | 88 | 39 | 15 | 0 | 0 |

There were 114 rises above 3 dB before adjustment, 46 after. No absolute difference worsened by more than 0.1 dB. The other 4,309 entry levels and all the measured release levels matched within 0.001 dB. See the [fresh comparison](../../local/instrument_practice/bow_slur/panel_fresh.json) and [first panel](../../local/instrument_practice/bow_slur/panel.json).

The missing 71128 Sarabanda had no viable entrance to the second B in the ordinary reader. The later [suspension experiment](../../dev/practice/suspension.md) got that reading to play. The table above preserves the actual comparison under the two original samplers.

## Listen and reproduce

[The combined 4/4 recording](../../local/instrument_practice/bow_slur/whole-combined.wav) includes both the late finger movement and the level adjustment. The second reading begins at 15.48 seconds. The change of pitch comes about 6.8 seconds into that reading. In the [combined 6/8 pair](../../local/instrument_practice/bow_slur/compound-combined.wav) the second reading begins at 11.34 seconds. To isolate just the gain adjustment, use the [same 4/4 fingering twice](../../local/instrument_practice/bow_slur/whole-pair.wav).

Begin with [the length comparison](BOW_RHYTHM.md#reproduce). Keep its 8859 preview. Start the sampler trial in a separate terminal.

~~~sh
CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1 .venv/bin/python -IB dev/practice/preview.py --port 8857
~~~

Run the following outside the server process. For rebuilt sessions append `--pins CONTROL TRIAL` to the browser test with the 8859 and 8857 session identifiers. If the control has a new checkout fingerprint, add `--current` to both native captures and pass each resulting filename to the corresponding panel run.

~~~sh
node dev/practice/slur_test.mjs
node dev/practice/bow_length.mjs --slur
.venv/bin/python -IB dev/practice/bow_levels.py bow_slur
.venv/bin/python -IB dev/practice/bow_listen.py
.venv/bin/python -IB dev/practice/slur_issued.py
.venv/bin/python -IB dev/practice/slur_issued.py --fresh
node dev/practice/slur_panel.mjs
node dev/practice/slur_panel.mjs issued_fresh.json
~~~

The [schedule test](../../dev/practice/slur_test.mjs) uses synthetic input signals with a mocked Web Audio clock. At 44.1 and 48 kHz, all 11 negative controls preserved their complete schedules. Three loud arrivals were limited by the 3 dB ceiling. The recorded comparisons above used the actual Web Audio engine and FLACs at 44.1 kHz.
