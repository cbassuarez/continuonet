# Bass viol timing panel

The eight-quarter opening gained a final-quarter division in 13 of 16 takes
at each tempo. The control gave none. Each set of 13 comprised 11 excursions
by a third and two upper-string reentries. This tests one way to articulate
the end of a long note. It leaves the earlier stretch of bowing alone.

## Reproduce the native comparison

Run from the repository root in separate Python processes. The reader is
R120 `4f134d4cd3f6` with the practice bridge and the written pedal option.

```sh
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
CONTINUONET_BOW_RHYTHM=0 .venv/bin/python -IB dev/practice/viol_time_panel.py
CONTINUONET_BOW_RHYTHM=1 .venv/bin/python -IB dev/practice/viol_time_panel.py
.venv/bin/python -IB dev/practice/viol_time_panel.py --compare
```

The files under `local/instrument_practice/` are `viol_time_baseline.json`,
`viol_time_trial.json` and `viol_time_pairs.json`. The first two contain every
request and receipt. The third records differences by take, event and part.
The measured sessions were `2a408c786e13` and `51faa8dc553e`. All 481 control
requests matched the archived `be26c5cd5bc9` proposal and output fingerprints.

## What changed

The panel pairs 29 exercises at seeds 96131 through 96146 and the 17 practice
forms at seed 71102. All 481 pairs matched on request, actual seed, keyboard
proposal and slot timing. Neither arm needed a replacement seed. Each exercise
has one target. Its other notes may cross bars independently, particularly when
a later note compensates for the variable opening duration.

| Scope | Slots | Control divisions | Trial divisions | Added | Removed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exercise targets | 464 | 214 | 239 | 26 | 1 |
| Remaining exercise slots | 3,440 | 824 | 1,015 | 191 | 0 |
| Complete forms | 1,341 | 118 | 117 | 0 | 1 |

Every added division came from an offer previously blocked because the host
crossed a barline. Its final quarter still fit a single bar. The two removals
expose the difference between a nominal return time and the preceding actual
release. Times below are seconds from the start of the reading, with events
numbered from zero.

| Take | Event | Excursion ended | Supporting pitch class entered | Finger returned |
| --- | ---: | ---: | ---: | ---: |
| q4-120, seed 96137 | 0 | 1.788678 | 1.794678 | 1.794678 |
| Rondeau, seed 71102 | 51 | 42.591883 | 42.600197 | 42.604492 |

The first source onset precedes the nominal return by floating point roundoff
alone. The second falls inside the finger change. Neither supported the played
third. The trial kept the original note in both cases. The other 16 forms
retained identical output fingerprints. Among the 1,015 issued trial thirds
across all scopes, the shortest overlap with any one supporting source note
was about 19 ms. Positive overlap alone cannot establish audible support.

Incoming hand state changed in 199 slots. Only eight also changed their notes,
all on a seven-quarter compensating host in `q3-90`. In those eight the only
incoming difference was the run count. Their spans exceeded four seconds,
well outside the 0.65 s slur limit where run count affects allocation. Each
had its own newly eligible ending. The Rondeau's changed run count at event 52
converged after that stroke. No other emitted changes, grip changes, changes
in echo decisions or changes in reversal counts appeared in these pairs.

## Measurement boundaries

- A division must produce extra note contacts beyond one contact per course
  per bow stroke. A returning third adds two, a lifted upper string adds one.
  A reversal alone can reattack both strings. The slow eight-quarter targets
  had 19 such course reattacks in each arm, excluded from the 13 divisions.
- The observer groups a declined lift and its retry from the same incoming
  hand at the same onset. All 13 trial retries left the emitted slot unchanged.
  This does not establish the effect of the fallback on detached bowing.
- The panel verifies the final notes against their fingerprint, physical
  course and fret, contact ordering, available bow travel and the return
  window. A third must belong to the written harmony. The overlap check
  uses the proposal's pitch class on the sounding interval, excluding the
  time spent reseating the returning finger. Only the viol is issued.
- The control's barline diagnosis replays its probability draw. Other
  rejection labels are observer estimates from pre-attempt geometry or
  observed draws. The comparison checks emitted notes separately from
  hidden state.
- At one written quarter the slow host averaged 2.18 s and never divided.
  At 1.5 quarters the 135, 90 and 45 bpm probes gave 4, 8 and 10 divisions
  respectively per 16 takes in both arms. Off, light, solo and silent
  targets had none. The phase probes in 3/4 and 6/8 retained their existing
  target notes. Sicilienne uses an explicit reduction in proposal probability.
  These counts describe the mounted policy on repeated seeds and chosen
  inputs. They do not validate a historical frequency, a learned dance
  preference, audio quality or human playability.
