# Independent native audit of one delayed neighbor

[Plan](PLAN.md) · [R036 verifier](guard.py) · [Results](results.json) · [Adversarial checks](negative.json)

**R038 delivered all 42 previously feasible requests at the exact registered timing, with zero other changes to the keys or fingers.** The remaining 34 positions kept their complete R036 readings. These 76 positions span 45 requests, of which 31 had at least one successful insertion. Of the 42 played turns, 25 moved the third and 17 moved the fifth. The first excursion was upward in 28 and downward in 14. A previously committed line blocked 17 positions. The other 17 exhausted the available directions over pitch, timing, finger and transfer constraints.

| Previously measured subset | R037 feasible | R038 played | Unchanged decline |
|---|---:|---:|---:|
| R028 exercises | 22 | 22 | 18 |
| R035 transfer exercises | 20 | 20 | 16 |
| Previously active in R034 | 33 | 33 | 29 |
| Previously plain in R034 | 9 | 9 | 5 |

The first two rows and last two rows partition the same 76 sites in two ways. Every request here specifies an exact position. The nine previously plain sites show what an explicit request can add.

The separate C-minor pilot on seed 71102 tested slots 3, 7 and 11 on organ and harpsichord with both qualities. **Both organ readings played D5–E♭5–D5 with fingers 2–3–2 at slot 3.** G5 stayed down over the A♭2 to G2 bass change, and B4 or B♭4 remained on its original schedule. E♭5 entered 479 ms after the major arrival and 494 ms after the minor one. The other ten requests retained their original performances, nine because of line commitments and one because support ended too soon.

All six protected requests declined without a change, three for omissions and three for invalid arrival positions. The ordinary call after the explicit tests retained the full original performance. Across 95 candidate calls and 52 ordinary source captures, there were no integrity failures.

## What the audit checks

[Capture](panel.py) runs the original and candidate readers in separate processes with the same written exercises, instrument, school and seed. Each ordinary performance is captured once, then each candidate request starts from its own reader call. The new argument is a zero-based arrival slot. An ordinary call follows the requested and protected slots on fresh exercise 25 to check for state leakage. Captures retain the actual MIDI, action schedule, voice records and finger assignments in the local directory. No player is patched.

[Comparison](check.py) loads the captured results in a separate R036 process. It independently recovers the host and the three new contacts by differencing the decoded performances. It checks the exact pitch motion, timing, octave, release and directional finger assignment against the R037 rule. Every other contact, assignment and transfer must match, including later music and the entire common tone. The written bass, upper root, moving third and fifth must all be down at the one-fifth probe. The test also requires the chord to remain supported into the return of the principal. The R036 physical checker, movement reconstruction, keyboard audit, MR06 and MR09 checks, written figures, directed motions and voice records are re-evaluated. It checks the returned route and status against those independent observations. Each declared decline requires identical MIDI, events, actions and assignments.

For the known panel, each played result must additionally match one of the previously recorded [R037](../../round037/settled/README.md) strict options by pitch, timing, fingers and complete MIDI digest. Any of those options is acceptable. The C-minor pilot uses the same rules without a prior option list. The quiescent controls include the start, approach, last slot, written light, an explicitly omitted position and zero ornament amount.

[Negative tests](negative.py) reconstruct all 72 prior strict schedules directly from absolute ticks. Their contact checks passed before introducing 19 deliberate changes per schedule. The guard caught all 1,368 changes, including a shortened held key, opposite third, unapproved finger, one-tick displacement, altered downstream note, removed bass support and a false outcome declaration. These test the external comparator, independently of the candidate's own refusal logic.

## Run locally

From the repository root after reproducing the [R037 settled study](../../round037/settled/README.md), with both archives and extracted players present, run

~~~sh
D=pretrain/round038/guard
P=local/round038/player-16c2763d2d43
.venv/bin/python -IB "$D/panel.py"
.venv/bin/python -IB "$D/negative.py"
.venv/bin/python -IB "$D/panel.py" "$P"
.venv/bin/python -IB "$D/check.py" "$P"
~~~

The detailed report is in `local/round038/guard/player-16c2763d2d43/report.json`. The aggregate output binds both seals, the input panel, code and case records by digest.

These are native Python requests for a post-solve option within one reader. The old panel was selected for faulty arrivals. Repetitions are dependent. This audit does not measure the preferred amount of ornament, historical practice, continuous playback, browser delivery or listener judgment.
