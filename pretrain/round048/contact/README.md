# Does a stroke preserve the accompaniment?

**All 59 gestures on the ordinary R048 path were isolated.** The remaining 205 requests and all 44 off controls kept the entire ordinary sound and hand unchanged. All 44 underlying readings matched R047. Every retained-seventh join survived, including the exact root contact. The two named reference controls still use their former path, including a change of one otherwise fixed finger in each redistribution.

| Gesture | Isolated R047 | Isolated R048 | Decoded R048 evidence |
|---|---:|---:|---|
| Held up | 5 | 12 | 172.36–173.46 ms between fresh keys, five inner holds |
| Held down | 6 | 13 | 172.50–173.46 ms, six inner holds |
| Crush | 12 | 13 | 41.54–42.39 ms overlap |
| Passing | 11 | 13 | 8.27–9.58 ms gap |
| Alternate | 6 | 7 | Three sweeps, at least 87.61 ms full lift |
| Redistribute | 1 | 1 | One key seven semitones above the written bass |

[R048 cases](cases048.csv) · [Results](counts048.json) · [Projection and examples](projection048.json)

[Projection](project.py) converted the exact registered schedules back to physical rows and MIDI on all 44 ordinary and 59 changed takes. These matched the source bytes and finger assignments. The separately reconstructed history matched the new attacks. In 38 gestures the activity bit changed at that event only. Two R046 case 10 spreads at event 2 changed the cue of an earlier unselected offer for event 18. Recomputing that offer on the new contacts still selected choice 2. The original log describes pre-stroke planning. This exercise used the native judge on complete takes and does not demonstrate continuation from an incoming hand.

For a direct comparison on the same chord, use R030 case 67 at 1.416 s. Both held spreads keep G5 sounding between E♭5 and C6. On R030 case 2 at 1.030 s, compare the overlap or release of E4 before F4 and the alternative left-hand A3. The R024 minor harpsichord exercise opens with the alternate gesture. These are timing observations without a listener verdict.

The [fixed exposed panel](panel.json) uses 44 ordinary requests plus two separate reference-study controls. It includes eight prior R046 repairs, twelve R047 cases, four memory exercises, twelve R024 examples and eight R030 cue exercises. The 20 retained-seventh cases account for 56 joins before expanding the mode choices. The repetitions, instruments and seeds are dependent. These exercises test mechanics and routing, not prevalence or preference.

## A control that moved the hand

The previous R047 reader changed 19 of 44 ordinary MIDI files on an explicit **off** request. A twentieth reading changed one finger only. Eighteen readings lost at least one previously verified seventh join. The earlier reader classified a stroke request as a separate study before selecting memory and planning the ordinary grip. The local stroke checked its own source accurately, but that source could differ from the ordinary take. Neither a successful local verification nor the presence of a decline log guarantees a controlled musical comparison.

Across the six active modes on ordinary readings, R047 sounded 70 gestures. Only 41 isolated the gesture under the checks below. Of 194 declines, 100 changed notes or fingers. Direct application of the original stroke function to the completed ordinary reading produced 72 gestures. Five changed a nonparticipating finger and eight touched an appended finish, leaving 59 isolated choices. R046 case 41 at event 11 is a useful refusal test. Redistributing the bottom right-hand chord tone to the left would move four otherwise fixed fingers.

[Plan](PLAN.md) · [Panel generator](panel.py) · [Capture](capture.py) · [Independent measurements](check.py) · [R047 results](counts047.json) · [R047 cases](cases047.csv)

## Checks

* Use a fresh ordinary reading for each configuration. Make seven separate public calls and try each unchanged private stroke on a copy of the original. Keep the first verified host in score order. All public calls use the exact same original arguments plus the selected mode. The two reference controls explicitly select a study. They are reported separately.
* Check the MIDI against every attack and release in the output, the key and finger witnesses, MR09, the verified movement and figure labels, and a stand-alone whole-hand judgment. For retained sevenths, test the actual rank arrivals, coverage and sustained root across the boundary. Lost holds count the disappearance of a sounding root. Altered holds include differences in its attack or release. A failed join can include more than one defect.
* An isolated gesture requires the same original MIDI digest, written score, voicings, marked directions, registration and clock. The only free contacts are renewed supporting keys beginning inside the target event. Every bass, every incoming carry and each other contact keeps its entire identity including the finger and any transfer. Original supporting pitches must keep their final releases. Reject changes at a marked cadence, written seventh, resolution, omission, appended finish or through an accepted memory decision. Compare measured activity across the complete piece.
* Recover each gesture from decoded notes. Held spreads must retain a real incoming key beyond both new attacks. Alternating sweeps require nine attacks with two complete lifts. The crush must overlap its destination and the passing dissonance must lift before the target. Redistribution must move the lowest fresh supporting key to track 1 between 7 and 12 semitones above the written bass. Mechanical checks cannot establish an acoustic or listener outcome.

Case strings use off, held up, held down, crush, passing, alternate and redistribute in that order. `=` means an exact control or decline, `+` an isolated gesture, `X` a changed control or decline, `!` a different source or other changed contacts, `F` a changed nonparticipating finger, `P` a protected site, `?` another failed isolation check and `E` an exception. The first matching category wins.

## Reproduce

From the repository root, use one interpreter at a time or replace `0 1` with the two shards `0 2` and `1 2`. Both workers must finish before the checks. Unedited native captures are private to local/round048/contact. All references come from prior original exercises.

```sh
D=pretrain/round048/contact
.venv/bin/python -IB "$D/panel.py"
for STROKE_ROUND in 047 048
do
  export STROKE_ROUND
  .venv/bin/python -IB "$D/capture.py" 0 1
  .venv/bin/python -IB "$D/check.py"
  .venv/bin/python -IB "$D/report.py"
done
STROKE_ROUND=048 .venv/bin/python -IB "$D/project.py"
```
