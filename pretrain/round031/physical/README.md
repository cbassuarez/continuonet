# R031 · A clear bass before the approach

**Place the pincé before the approach if requested and feasible. Keep the approach and arrival themselves clear.** The current reader can play a short principal–lower neighbor–principal figure on one exposed harpsichord bass. It cannot apply this ornament directly to a recognized cadence. A statistical gate can still choose whether to take an available turn. It needs a genuine option to play plain.

## What the physical reader allowed

The [fixed probe](PLAN.md) covers eight exercises, four practices, three seeds and 96 complete readings on sealed R030 `aaf652a923e2`. Variants share exercises, sites and draws. Of 660 bass attacks, just 21 yielded a verified candidate. Each of these readings had exactly one option. No ranking among candidate sites could change these choices. See [results by role, exercise and practice](probe.json).

| Primary test | Readings | Designated cadence pairs | On either cadence note | One event before the approach |
| --- | ---: | ---: | ---: | ---: |
| Terminal 763, major and minor | 24 | 24 | 0 | 0 |
| Terminal sixth, long and short | 36 | 36 | 0 | 0 |
| Terminal tonic | 24 | 24 | 0 | 14 |
| Internal tonic | 12 | 24 | 0 | 7 |

All 60 preceding half-cadence positions failed the written length, register or adjacent semitone rules. In the tonic group 19 preceding positions failed upper clearance and eight lacked enough sustain. The unmodified readings added 20 left-hand octave supports across the whole panel. They produced no lower turns. Zero ornaments, light, low, fast and organ controls each kept their original MIDI. The site check is a single request at event 2 for each negative control.

The [additional lead-in study](FLANK.md) deliberately supplied more room before the descending semitone. Eight of 24 readings then supported a turn. The four 763 readings preserved the local third, held seventh and both moving lines, with no flagged fault. All four sixth readings had a pre-existing doubled departing bass warning on both sides. Keep those four as diagnostics. All 24 approaches and arrivals remained ineligible. These probes demonstrate reachability under the existing guard. They supply no evidence about relative floridity. See [individual results](flank.json).

For an executable clean example use the sealed reader with `key='Cm'`, `meter=4`, `bpm=70`, `school='continuo'`, `instrument='harpsichord'`, `seed=71102`, and `text='C3*2 F3 Eb3 | Ab2:763*2 G2:85n3*2'`. Add `pince={'event':2}` to hear E♭3–D3–E♭3 before A♭2. The restored E♭ lasts 724 ms and the lowest sounding upper note during the turn is 19 semitones above the principal. Substituting the written `G2:853*2` gives the same figure before the minor arrival. This study tested verified note schedules only.

## How to connect a decision

1. In the existing reader, after solving the ordinary notes and before committing the hand, derive the allowed events from the same filters as `r024/bank/turn24.apply` and `safe24.opportunity`. Preserve omitted slots, mandatory motions, cadence exclusions, instrument, user settings and playing surface. Check `event < keep` before evaluating any probability for a continued job. A call with no retained candidate returns the original.
2. Validate a surviving choice with `turn24.apply(p,event=i)` on the uncommitted reading. Require `round024.pince.status == 'explicit'`, then run the existing continuation judge and verify the retained physical body. The public `reader.chains(**cfg,pince={'event':i})` reproduced all 29 individually verified positive offers across both panels. The no-history full-segment judge accepted each. Actual incoming hands require their own judgment. Keep the original if an offer fails. Avoid adding a turn after the continuation digest or R030 history has been sealed. Measured recall already requires a separate request.
3. The current empty request `pince={}` effectively asks for a turn wherever feasible. It ranks potential sites by the joint probability of a **written single mordent** and stops at the first one that verifies. The first panel's scores were only .000114–.000383 per surviving site. These scores are neither a threshold nor a general ornament budget. Ordinary generation may add octaves and an occasional two-hand collected roll through other paths. Other predicted sign families have no corresponding left-hand executor here.
4. To evaluate a future gate, define the label on eligible exposed sites, split by independent work, test probability calibration on held families and include all-plain and matched-duration controls. A model of any mark needs a separately validated conditional family. Keep one optional turn per job. If site probabilities are ever justified as independent pre-cap Bernoulli estimates, conditioning on at most one gives weights 1 for plain and p/(1−p) per eligible site. That independence assumption has no support from this panel. Prefer direct validation of the realized plain and turn frequencies at the job level. Separate explicit forced examples from predicted choices.

**Preview check.** On the short C control at seed 813, `continuation={'keep':2}` with `pince={}` changed the full MIDI and reported an explicit turn at event 2, yet the retained 13-contact token matched the original exactly. With `keep=3`, the retained contacts increased from 22 to 24. Counting only a changed source digest would falsely credit the discarded preview.

## Clarity checks and limits

The [probe](probe.py) checks every unrelated MIDI note, finger and transfer, the original principal onset and final release, unchanged clock, registration and cadence motion, native keyboard checks, physical ledger, direct reader call and full no-prior hand judgment. The [follow-up](flank.py) additionally recomputes the approach report on the actual notes. Each initial principal uses its old finger again on the return. In the fixed panel the returned principal lasted 498–673 ms, 74–80% of the original gate. The shortest gap to an upper pitch was 15 semitones. The minimum modeled left-hand travel margin across an entire reading was just 2.8 ms.

Retain the current 9-semitone upper separation, no simultaneous left additions, and no chromatic collision against the auxiliary. The screen protects from 58 ms after the attack through 65 ms after the return against competing upper attacks. The independent MIDI check allows 1 ms for rounding. Preserve 310 ms and 55% sustain subject to tick rounding. The onset intervals, about 91 and 80 ms, derive from only [six lower returns](../../specials/returns.json) by one player. These are mechanical safeguards. A future clarity test should compare same-level, same-registration matched renders with only that turn changed. Measure release tails through the auxiliary, principal audibility on return and the following bass attack, then check by ear whether the bass and arrival remain identifiable. No acoustical or listener verdict follows from MIDI alone.

[Earlier placement evidence](../../specials/left/README.md) · [Existing R024 insertion](../../round024/bank/README.md) · [R027 ranking failure](../../round027/bass/README.md)

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -IB pretrain/round031/physical/probe.py &&
.venv/bin/python -IB pretrain/round031/physical/flank.py
```
