# A full 763 on the key that stays down

[Plan](PLAN.md) · [Panel lock](frozen.json) · [Proposal](arrival61.py) · [Earlier diagnosis](../../round060/support/README.md) · [Development](dev.json) · [Fresh](held.json) · [Older controls](prior.json) · [Directions](directions.json) · [Guard checks](guards.json)

The R060 reader already supplies the full approaching and arriving grip for at least 80 ms in **96 of 96** fresh joins. The proposed release rule preserves every one. On four exposed misses in three other lines it restores the approaching grip without changing the attacks, tempo, written motion or fingering. The 80 ms threshold is a mechanical design target. This study tests feasibility and preservation. It does not estimate a listener preference or justify a blanket increase in duration.

## What actually changes

A previous attack of the same pitch cannot by itself satisfy this test. The same held upper key must be physically down when all three intended upper pitches and the written bass sound together, on each side of the bass step. The trial compares the longest such window in real time on each side, using decoded MIDI and separate interval intersection against the native result. Damper or room resonance does not count.

| Exposed R060 request | Upper key retained | Changed lift in ms | Approach before → after in ms | Landing in ms |
|---|---|---|---|---|
| R054 trial 14, D minor, V | A4 | D4 +288.03 and G4 +28.91 | 0 → 80.52 | 2945.98 |
| R054 trial 20, G minor, V | D4 | E♭3 bass +1385.26 | 0 → 80.29 | 2006.43 |
| R059 transfer 28 and 30, G minor, v | D5 | C5 +42.97 | 37.50 → 80.47 | 1546.88 |

The total moves from 9 to 13 successes in 13 development joins across eight calls. Requests 28 and 30 share the line and use different title and meter settings. The R059 cases use their registered fixed quarter clock, the R054 cases their own performed clock. The long E♭3 is a substantial articulation change. It grows from 32.0% to 86.5% of a 2541 ms slot and leaves 343 ms to reach D3. A more restrictive instrument, duration and release range should be evaluated separately. This prototype includes the bass branch without that additional range filter.

## What is protected

Only try the first fix that passes on a fresh, uncommitted whole reading. Require a literal descending semitone, 763 to 853, one exact common key, all previously required joins in place, under 80 ms before and at least 80 ms after. Consider the slot start and existing attacks or lifts as window starts. End the new overlap on the first tick at or above 80 ms. Prefer fewer edits then the shortest combined extension. Try at most four plans per deficient approach. Skip parts, omission, patched or transported states and protected lines. No construction of a new common pitch or alteration of a note crossing the bass change.

An upper proposal extends at most two local notes, each originally at least 30 ms long, by at most 350 ms. A bass proposal extends a single undoubled written bass by at most 60% of that slot with at least 100 ms still available. The two branches cannot combine. Check the original and revised fingering including transfers, keyboard releases, cadence joins, motion, heard activity and voice labels, memory observations and performance record. Rebuild actual events, contacts, observation, support and MIDI evidence while keeping the initial decision and prior observation available. No later choices are redrawn.

The thumb on C5 in request 28 can release at tick 18343. At tick 18432, a 150 ms target, the original fingering fails the move to B♭4. All four changed exports passed with zero further edits and zero pause. The empty continuation matched the ordinary corrected reading. Cut, identity projection, anticipation disabled and reference-study controls retained the original output, including hand state. Twelve synthetic guard cases declined and six mutations of actions, fingers, trajectory, voice, support or source evidence failed verification. The original request reproduced after those calls.

## Independent designs

Four new lines were screened against 282 prior pitch-interval shapes before any reader call. Each has two statements followed by a separate tonic. Cross two arrival qualities with 3/4 and 6/8 and both keyboards. The resulting 32 ordinary calls plus 16 requested opening waves produced 37 distinct MIDI digests. Three requested waves played and thirteen declined to an ordinary reading. All 48 calls returned performances. Across 4,461 contacts, 231 earlier bound targets and 48 marked motions, no changed MIDI, assignments, transfers, register, tempo, bind targets or obligations occurred. The shortest full windows measured 123.28 ms approaching and 82.14 ms arriving. There was no independent repair opportunity in those four designs.

The two C minor exercises supply 24 major and 24 minor A♭2 to G2 arrivals counting repeated and requested variants. Every one keeps G4 across the change. Forty use C4–F4–G4 into B3 or B♭3–D4–G4, eight use F4–G4–C5 into D4–G4–B4 or B♭4. These are inversions of the requested upper pitch classes. The G is never the lowest upper pitch in this fresh set. Both descending chord directions are present in all 48. The actual last and first pitches within each moving rank match both structural pairs in 42. In the rest, a moving line intervenes. Neither pair of moving voices needs to lift and restrike exactly at the bass attack, and none of these 48 examples does both in lockstep.

## Where release alone falls short

The older [R045 transfer panel](../../round045/transfer/README.md) is an additional regression check on 12 lines. Its results were known in earlier rounds. On R060, 222 of 240 joins in 96 calls already met 80 ms. Sixteen approaches fell short and two landings were short. The latter two remain outside the proposal. Wrapping the R060 support call with the prototype raised this to 225 of 240. Cases 32, 36 and 71 changed. The other 93 reproduced the original MIDI and hands. All 10,284 contacts, 592 bound targets and 98 marked motions passed the paired checks. The one extra bass extension in case 32 would take a short slot to only 33.2% sustain. The subsequent build excludes it.

* [Copied contact tests](limits.json) isolate all five short C minor approaches. For case 0 a 17.13 ms extension to F4 would yield 80.24 ms with 199.25 ms left. Its attack belongs to the previous slot. It would need a separate test of ownership and feedback over both slots. This release rule deliberately leaves keys from earlier grips alone.
* In cases 60–63 the last C5 enters just 120 ticks before G2. Lengthening both F4 and A♭2 would leave only 10.59 to 11.49 ms to the change. Three such extensions fail the native fingering and all four break the movement-time guard. These observations are bounds on copied assignments, without a played intervention.
* In cases 16 and 18 an earlier support departs long before the actual retained key. In 20–23 and 95 a moving part conflicts with the complete stationary grip. Another release nearby cannot supply the intended support without changing the moving line.

## Narrower R061 build

The [sealed comparison](player-15f7a68cc400.json) uses the native reader at checkpoint `15f7a68cc400`. The [build](../build.py) narrows the additional bass option to harpsichord descents lasting at least 1.5 seconds whose final duration falls within the measured release range. Trial 20 still qualifies. The trial replayed the eight exposed development cases, all 48 fresh requests and all 18 earlier requests with short windows. It preserved 7,551 contacts apart from the seven documented lifts, 373 earlier bound targets, 84 marked motions and every landing window. The six changed performances exported with zero added delay and zero further edits.

| Native R061 subset | Calls | Before | After | Changed readings |
|---|---:|---:|---:|---:|
| Exposed development | 8 | 9/13 | 13/13 | 4 |
| New panel | 48 | 96/96 | 96/96 | 0 |
| All R045 calls with a previously short window | 18 | 30/48 | 32/48 | 2 |

R045 case 36 lengthens A3 by 2.28 ms and case 71 lengthens G4 by 7.80 ms. Both changes are tiny and should be described as threshold crossings. Any perceptual benefit remains open. Cases 8 and 32 are short bass slots and unchanged. The R061 subset does not measure the rate across all 96 prior jobs.

### Literal upper order with G lowest

Four supplementary [matched 6/8 cases](player-15f7a68cc400-order.json) selected after inspecting the R045 controls give the requested bottom-to-top pitches over A♭2 to G2. In each, G3 stays on the right thumb, C4 descends to B3 or B♭3 and F4 descends to D4. The two pairs are directly adjacent in their respective sounding ranks. These positive controls are identical to R060. The timing measurements refer to the longest common window and include the written bass.

| R045 index | Keyboard | Arrival | 763 ms | 853 ms |
|---|---|---|---:|---:|
| 56 | Harpsichord | V | 607.62 | 829.05 |
| 57 | Harpsichord | v | 607.62 | 777.63 |
| 58 | Organ | V | 790.34 | 1034.24 |
| 59 | Organ | v | 790.34 | 498.52 |

## Reproduction

Use the R060 archive and extraction verified by [readings.py](readings.py). The paired scripts invoke the ordinary reader twice per input. The [second invocation](check.py) wraps the existing support call in memory for that job only. This is equivalent to adding an import of `arrival61` beside `support54` at R060 `r029/join29.py` line 411 and using `arrival61.apply(support54.apply(first))` at line 413 and `arrival61.apply(support54.apply(p))` at line 510. The existing rejudging branch stays intact. These scripts leave the archive, reader source, server and player unchanged.

```sh
d=pretrain/round061/arrival
mkdir -p local/round061/arrival
.venv/bin/python -IB "$d/freeze61.py"
for stage in dev held prior
do
    .venv/bin/python -IB "$d/readings.py" "$stage"
    .venv/bin/python -IB "$d/check.py" "$stage"
done
.venv/bin/python -IB "$d/detail.py" dev held prior
.venv/bin/python -IB "$d/guard.py"
.venv/bin/python -IB "$d/limits.py"
.venv/bin/python -IB "$d/sealed.py"
.venv/bin/python -IB "$d/order.py"
```

The last two commands use the extracted seal named by [candidate.json](../candidate.json) and write separately by seal. The evidence above refers to ZIP SHA-256 `0fdacacdd5dd59dce3ecfb170740304a12d92041d0d7689f362451d00bc5282a`.
