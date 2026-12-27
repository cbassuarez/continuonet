# A small breath when the ground returns

**The ordinary reader sometimes breathes, sometimes keeps only two keys, and sometimes finds a closer upper inversion.** The hand that arrived at the last bass matters. We did not isolate a causal effect of its explicit recent-key cost. A new predictor of short upper silences transferred overall, but failed an important downbeat check. I recommend keeping that predictor diagnostic and allowing the separate timing offer only as a private experiment.

[Question and rivals](PLAN.md) · [Open grounds](Open.md) · [Learning protocol](LEARNING.md) · [Physical comparison](MECHANICAL.md) · [Confirmation](CONFIRM.md)

## What the ordinary player did

These are 56 R026 readings of 14 original short grounds in four meters. Each ground has four draws. The eight closed designs use three statements, the six open designs two. Instrument, floridity and practices differ between the sets. These are engineering probes of the sealed [R026](../../round026/README.md) player, with no clause marks or explicit movement requests.

| Position | Opportunities | Upper breaths | Two-key grips | Late fills | Closer upper inversions |
|---|---:|---:|---:|---:|---:|
| Last bass before a return | 88 | 7 | 0 | 13 | 5 |
| First bass of the new statement | 88 | 6 | 2 | 11 | 0 |
| Two bass changes before the final attack | 56 | 10 | 2 | 13 | 5 |
| One change before the final attack | 56 | 5 | 0 | 1 | 0 |
| Final arrival | 56 | 0 | 0 | 0 | 0 |

A breath requires 45–250 ms of complete silence in right-hand contacts, no held key crossing the bass, and a fresh entrance between 75 ms early and 120 ms late. This can happen in the same register. A two-key grip requires exactly two keys at 120 ms and no other pitch during that first harmonic slot. A late fill has more than two sounding together later. These labels can overlap. A two-key grip can contain an octave. The observation alone cannot show whether the player intentionally omitted a note.

Sixty-one of the 64 closed returns had directed obligations and 40 had held keys. All six return breaths and both return dyads occurred on the open designs. Across the 288 nonfinal positions, a breath occurred at 3 of 183 when at least one right-hand finger was busy immediately before the cut, and 25 of 105 with an empty hand. In 121 of those 183 busy cases a held key itself excluded a breath. Of 22 shifts of at least five semitones, six had breaths and none sustained a true dyad. The sample gives little basis for an automatic distant thinning rule.

The ten inversions changed pitch-class order within the right hand while preserving its pitch-class multiset and the written bass. The original intended move was at least five semitones by midpoint. Both the new guide and the performed midpoint moved less. In seven cases the exact revised grip also sounded at 120 ms. In the other three, only the nearer position was confirmed. For instance, two steps before the end of `descent` at seed 27001 the guide moved from D–F–A to F–A–D. The hand stayed centered, avoiding an eight-semitone shift.

A shadow calculation removed only the explicit 75 ms recent-key cost in voice11.prepare on the same local choices. The learned forecast still heard the original contacts. Score, policy noise, other costs and movement direction remained fixed. **Zero of 84 eligible calculations changed either proposed grip.** The 32 closed readings exactly reproduced their initial MIDI. This finding leaves open effects of the learned forecast, other hand history and the physical solver. There was no changed shadow choice to replay on its own.

[Closed counts](ordinary.json) · [Shadow and open counts](cost.json) · [Revoicing confirmation and MIDI checks](readback.json)

## What transferred from ACoRD

The [portable diagnostic](breath27.py) and [weights](weights.json) estimate the chance of an upper silence at any supported join, including small moves. [Fit and evaluation](fit27.py) re-extracted all 12,523 supported R022 joins from 175 credited takes. The observation ends 75 ms before the bass. Require one to five distinct, plausible upper keys still depressed at that horizon. This removes 2,194 joins. The remaining 10,329 divide into 5,607 in works 1–3, 1,821 in work 4 and 2,901 in work 5. Aligned bass is excluded. A remaining pitch above the previous bass is a proxy for an upper contact. Finger and hand labels are unavailable.

A fixed ridge logistic fit builds on written score, estimated pace, prior grip and the two most recent measured gaps. The additional features describe the number of active keys, their height and width, common tones, age of the last attack and oldest active contact, recent surface activity and movement since the initial grip. The outcome uses the R022 upper-contact observation. It is a measured pre-attack gap regardless of travel distance. The schedule is aligned retrospectively, and no later release time is a feature. Each player has equal weight, then works within player and takes within work. These works have appeared in earlier studies. Only this fit holds them out.

| Held work | Recent loss | Add occupancy | Shuffle occupancy within take | Brier before → after | Players better | Held-player wins |
|---|---:|---:|---:|---:|---:|---:|
| 4 | .3623 | .3355 | .4155 | .1038 → .0991 | 7/7 | 7/7 |
| 5 | .3418 | .3091 | .3927 | .1027 → .0957 | 7/7 | 6/7 |

Loss is in nats. Near joins also improved on both works. On manually anchored subsets, loss improved slightly but Brier worsened on both. Overall predicted silence was 10.1% against 12.0% in work 4 and 13.3% against 12.1% in work 5. Most importantly, on downbeats the extra features worsened work 4 loss from .4894 to .5045 and improved work 5 from .5435 to .5137. These five works provide no explicit ground returns. The learned cue is unsuitable for deciding when to breathe on a repeated ground. [Complete estimates](transfer.json) include calibration, exclusions, players and alternate arms. The predictor requires only breath27.py, weights.json and the existing R022 movement module.

## What the separate timing proposal can do

Use [wait27.py](wait27.py) plus [reassign.py](reassign.py) in a package under the same reader lock. For a private test only, call `p = wait27.plan(p, packet, respond, report=log)` immediately after `binds26.plan` on the ordinary unmarked cadence path, before the trace is popped. Pass an empty list for log. Keep explicit clauses, recall, alternate studies, strikes, turns, upper options and return experiments separate. The study uses the first complete written repeat only. It never declares a clause from a leap or from the mere proximity of an ending. The learned files are unnecessary for this offer.

The planner compares a provisional complete solve before playback. It uses R024's existing under-10-ms right-hand margin warning. This margin measures clearance under the hand model. Physical strain is unmeasured. It checks for two or three free supports, a genuine new statement, no tied note or directed entrance, and enough time for the entire original grip. It enumerates alternative fingers on these keys while holding every other assignment fixed. If any alternative clears the target by at least 10 ms while protecting later tight margins, the offer abstains and reports the alternate witness. It does not silently change that fingering.

Otherwise it permits one original-seed proposal. It waits for about 55 ms of upper silence while the bass enters on time. Only the new support onsets can shift, all together by at most 40 ms. The proposal runs before keyboard commitment and feedback. The inherited solver and final physical guard must pass. The full score, voicings, registration, tempo, every other onset, all releases, all fingers and transfers, including the **entire left hand**, must match. The 55 ms target and 40 ms limit are editorial. This is an offline paired offer, unsuitable as a live prediction from the provisional performance's future finger assignments.

The [frozen panel](confirmed.json) contains 16 new contours free of full-ground transpositions of the prior lines. Four draws each target relatively plain openings. All 64 played, four were eligible, three passed, and one changed other contacts and was discarded. All three passes were organ readings. None of the 32 new harpsichord readings had an eligible offer. The predictor assigned only 1.8–3.6% silence probability to the three passes. That disagreement reinforces keeping the mechanical test separate.

| Ground | Meter | Seed | Delayed keys | Additional wait | Margin before → after |
|---|---|---:|---:|---:|---:|
| late_bass | 2/4 | 27316 | 2 | 35.44 ms | 9.36 → 44.80 ms |
| rising | 3/4 | 27318 | 3 | 18.01 ms | 3.06 → 21.07 ms |
| up | 6/8 | 27334 | 3 | 15.60 ms | 6.07 → 21.67 ms |

Across these readings only eight of 143 MIDI contacts changed. The other 135, including all 45 left-hand contacts, agreed exactly. A silent substitution remained intact. In the four earlier pilot cases two passed, one had a sufficient fingering alternative, and one was rejected for other changes. Eight controls including the short 3.12 and a suspension stayed identical. All 76 comparison requests played. A refusal, an interrupted callback and a future-contact perturbation passed the [additional checks](checks.json).

At 3.566 seconds in the `late_bass` exercise the bass proceeds on time and the two right-hand octave attacks wait 35.44 ms. Compare the local [ordinary reading](../../../local/round027/travel/347b368211e21ba3c5884e2724252c597b9ccccac11cb82383daf8a2390a7ff8.mid) and [offer](../../../local/round027/travel/3b61525dd1ae2a5dddfbe74c52cc85fb6bed84d7e9abf3feede1ba4b5dfe452a.mid). These are verified MIDI differences. No perceptual or historical preference is claimed.

[Pilot](pilot.json) · [Controls](controls.json) · [Fresh panel](fresh.json) · [Readback](readback.json)

## Reproduction

Only the isolated Python path was exercised. No archived player, worker or site was edited. The study uses local/round026/player-536b00dd570f, the original local ACoRD ZIP and the existing R022 extractor. The measurement adaptations and tensors carry the original [credits](../../../player/SOURCES.md) and [CC BY-NC-SA license](../../../player/ACoRD-LICENSE.txt). Original exercise pairs remain in ignored storage.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round027/travel
mkdir -p local/round027/travel
.venv/bin/python -IB "$D/observe.py"
.venv/bin/python -IB "$D/cost.py"
.venv/bin/python -IB "$D/fit27.py"
.venv/bin/python -IB "$D/confirm27.py" freeze
.venv/bin/python -IB "$D/confirm27.py" pilot
.venv/bin/python -IB "$D/confirm27.py" controls
.venv/bin/python -IB "$D/confirm27.py" fresh
.venv/bin/python -IB "$D/readback.py"
.venv/bin/python -IB "$D/check27.py"
```
