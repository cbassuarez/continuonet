# Performed cues on transfer 53

**The stroke at the corresponding position changed the score of the decision, but the return stayed identical.** Four interventions elsewhere in the earlier statement changed the attack order on the return. Two share a seed and the same response. This is an exploratory follow-up on a selected synthetic exercise. It is separate from the locked transfer result.

## Primary question

Use the two jobs at zero-based index 53 of the [transfer panel](../transfer/panel.json). Only the first seed changes across blocks. Within each block use exactly that seed for the plain first statement and the one with a stroke. Keep its first 12 bass events and pass the actual verified hand into the ordinary second reading at seed 511915. The appended two-event preview contributes no observed activity.

All 80 first statements played. Two allowed an isolated gesture at local 4. At 517903 the admitted crush and passing strokes kept the original active flag. At 517922 a crush changed that flag from 0 to 1 while every other measured feature and the outgoing hand's 1.1-second travel window matched. The recurrent contribution at local 4 of the return rose from +0.894094 to +0.995340. Both readings crossed the same plain-to-free threshold of +0.418728. Both delivered the same return MIDI and final hand. The previously tested seed 511884 belongs to [the original single-seed check](../cue.json).

## Exploratory positions

After this primary result, keep the same 80 seed blocks and test other earlier positions that reach the target's 16-observation history. Positions 0 through 3 have already left this window and 10 and 11 are protected. The source position is zero-based. The number back counts bass onsets before local 4 of the next statement. For each event stop after the first permitted stroke in player order producing a changed flag.

| Earlier position | Events back | Seeds admitting a stroke | Single-flag pairs |
|---|---:|---:|---:|
| 5 | 11 | 24 | 23 |
| 6 | 10 | 28 | 26 |
| 7 | 9 | 10 | 10 |
| 8 | 8 | 27 | 24 |
| 9 | 7 | 3 | 3 |

These 86 paired interventions came from 51 first seeds. The tests reuse the same bass, keyboard, and return seed. Neither the 86 nor the 51 are independent musical examples. Names of admitted modes describe the first legal change found by the screening order.

Every pair played with the original draw and the same verified second-plan reference within the pair. Four changed a decision and all four reached a different ordering of the three upper attacks. Only three distinct response pairs occurred. The target retained all three pitches, releases, 0 activity flag, and total attack count in each. Timestamps below are relative to the start of the second statement. Each cue is a separate comparison against that seed's ordinary first statement.

| First seed | Single earlier stroke | Return at local 4 | Changes after local 4 |
|---|---|---|---|
| 517916 | rise at 7 | At 3.375 s G4 moves 60.58 ms earlier, before D4 | Next F4 attack one tick later |
| 517916 | crush at 8 | Same return as the preceding comparison | Same one tick |
| 517949 | rise at 6 | At 3.375 s B♭4 moves 58.86 ms earlier, before G4 | Also shifts entries on the next chord and changes the placement and lengths of the following upper notes at local 6 |
| 517973 | held_up at 5 | At 3.315 s D5 moves 53.93 ms earlier, before B♭4 | Next D5 attack three ticks later |

The two examples on 517916 are particularly clean. The earlier rise retimes two attacks while the crush inserts a brief dissonance in a different chord. Both change a previously inactive observation. The same return score +0.324169 moves to +0.488853 or +0.490215. This crosses the +0.418690 threshold for a plain-to-free change. The matching observation twelve events back remains inactive. Only a played activity difference **nine or eight events back**, respectively, separates the inputs. All other first-statement observations and the measured prefix of the return match. The two other examples supply ten- and eleven-event separations.

### Intervention checks

* For the primary changed flag and all four exploratory changes, the verified first hand retained the clock, bass, all assignments outside the stroke, the complete outgoing travel window, written history and every observation apart from one flag. Reassembling the two actually retained hand schedules including the join pause passed physical and substitution checks. Returned assignments stayed exact before local 4. The entire lower hand, tempo and registration matched. None of the four exploratory changes altered any measured activity flag of the returned statement.
* Removing only the earlier flag changed by the stroke, retaining the last four rows alone, suppressing older activity, or retaining timing alone removed the contrast at the decision in all four cases. Muting only the corresponding twelve-back flag left three contrasts and eliminated the one at 517973. This is a numerical ablation. No altered history was played.
* Three unchanged returns had different final hand digests. Replaying those pairs confirmed identical keys, clocks, fingering and all other fields. The only difference was the first of sixteen history rows. It preserved the earlier flag at position 9 across the thirteen-event final request. Both hands were closed.
* Interrupting the evaluation of the correction left the input hand unchanged. Ordinary replay matched the earlier recorded result on all five detailed pairs. At a separate ten-event interrupted cut every stroke was still admitted, no complete ground was carried, and each plain and stroke pair yielded identical second MIDI with zero offers. The shorter cut is a boundary control and also changes the intervening music.

## Reproduce

[Plan](PLAN.md) · [Results](results.json) · [Legal screen](screen.py) · [Native pairs](trial.py) · [Replay checks](validate.py)

The native ordinary reader generated every initial statement. The feasibility screen uses its exact grouping guard, ordered R048 stroke path, kept-hand validation and measured observations. For every isolated flag change, both complete first and second calls were executed through reader.chains. The only intervention in the request is stroke on the first call. No modified histories were returned to the player. The numeric muted controls are retrospective scalar checks on measured data. Reported offer and response are separate. No instrument playback or listener judgment was used.

Use a single worker in the repository root. Temporary captures stay under local/round051/performed and are only for this run.

```sh
d=pretrain/round051/performed
py=.venv/bin/python
"$py" -IB "$d/screen.py"
"$py" -IB "$d/trial.py"
"$py" -IB "$d/screen.py" --extra
"$py" -IB "$d/trial.py" --extra
"$py" -IB "$d/validate.py"
"$py" -IB "$d/report.py"
```
