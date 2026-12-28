# Leonarda, the five-D3 control

The archived practice reduction of the *Sonata duodecima* uses five rearticulated
whole D3s at the start. The input and settings are in `leonarda_hand_audit.py`
so a later edition of the preset can be checked independently.

Run `.venv/bin/python -IB dev/practice/leonarda_hand_audit.py --all` from the
checkout. The script parses the archived address with the site, observes the
successful native practice reader and checks the bridge schedule against the
finger assignments, MIDI and performance clock for the entire piece. It writes
JSON to stdout. The default playing seed is 71111. The address used character
seed 71102. Without a saved take or a fixed playing seed, the original tab's
exact performance cannot be recovered from that address.

## Baseline

On R106 `player-b395658cc482`, using the practice bridge before any pedal
correction, playing seed 71111 produced MIDI digest
`fb130736e17d51ff6ac61e897696709d0e658847351fdb6d7d14d96f2d7f13ba`.
There were 84 verified contacts in 52.322 seconds. The left thumb repeated
D3. The right hand used fingers 1, 2, 5 over F4, A4, D5, a span of nine
semitones. The F4 release in this control is later than in the reported tab.

| Written D3 | LH on–off (s) | New RH attacks | RH keys carried at onset |
|---|---:|---|---:|
| 1 | 0–4.231 | F4, A4, D5 at 0.0745 s | 0 |
| 2 | 4.332–8.644 | none | 3 |
| 3 | 8.699–12.731 | none | 3 |
| 4 | 12.964–17.306 | none | 3 |
| 5 | 17.362–21.438 | none | 3 |

The right-hand keys came up at 20.646, 21.379 and 21.467 seconds respectively.
Their one-shot samples lasted 7.181, 4.600 and 4.961 seconds at the playback
rates in the site's `instrument.json`. These are decoded buffer lengths divided
by playback rate, excluding the room and separate release samples. All three
dry sounds had ended before D3 number three. A line on the upper staff records
the interval between key down and key up. It says nothing about remaining
acoustic energy. The hand check is a physical feasibility check.

R106's `play.py` sets a full gate for common pitches in identical successive
grips when the next entry does not require a fresh attack. A key still down at
the boundary can pass to `keybed.Bed.extend`, which moves its release forward.
Unless a change of voice or division intervenes, the operation can repeat.
For a plucked keyboard, test renewal of a free voice during proposal and
release planning while preserving required ties, fingering, silence and the
committed past. Verify movement as new scheduled attacks in the later pedal
bars and check the audible result separately in the browser.

Run the same command with playing seeds `71102 71111 71107 71128 71136` to
compare different outcomes. Baseline RH attack counts by D3 are
`[3,0,1,1,1]`, `[3,0,0,0,0]`, `[3,7,6,6,4]`, `[3,0,0,0,0]` and
`[10,2,0,0,3]`. The last three takes include later finger substitutions.
Use `substitution15.verify` and transfer start and end ticks before treating
an apparent reuse of the original attacking finger as a conflict.
