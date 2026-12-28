# A delayed ornament in one voice

I can let two parts ring while a third finger briefly leaves its key. Where a player has already proposed repeated dyads, I can exchange some of those repeated attacks for a double return. On the example below the hand gives up one strike, leaves a longer pause after its spread and puts the third back exactly where it would otherwise have landed.

## What I found

I compared eight original moving basses in four schools, using the same requested settings for each sealed reader. These are first statements at Florid, with their actual performed durations. The two groups differ in membership when the performed tempo changes. A pitch class outside the figure is a clue to motion. This count includes passing and dissonant notes and says nothing about whether a passage is good.

| Reader | Slots at least 2.1 s | Upper attacks there | Slots with any off-chord pitch | Multiple-key groups after the first group | Exact repeated multiple-key groups |
|---|---:|---:|---:|---:|---:|
| R115 | 205 | 1394 | 91 | 30 | 0 |
| R120 | 203 | 2629 | 130 | 27 | 0 |
| R128 | 205 | 1792 | 67 | 103 | 14 |
| R161 | 205 | 1792 | 67 | 103 | 14 |
| R165 | 205 | 1792 | 67 | 105 | 14 |

An attack group extends through 60 ms from its first onset. I count recurring unordered groups within the same written slot, excluding the opening group. Over the shorter slots R115 had 28 of 55 with an off-chord pitch, R165 had 30 of 55. The change on the broad chords predates the most recent readers. R120 could carry long passages on virtually static harmony. In R165, `r122.speak122.window` reserves some longer grips, `voice15.Player.arrange` then leaves them clear for `r126.touch126.play`. This last proposal can renew quicker and can press two keys more often at the high setting. Every returning key comes from the grip. The displaced ornament and the extra attack therefore have different causes. Uninvited variation, an actual hand denial and a reserved long chord also have different causes. The short chaconne and the long passacaille were kept out of selection. No user recording, external performance, new fit or preference labels enter this study.

## A working change

The portable files are `couple170.py` and `dispatch170.py`. I intervene on an ordinary successful harpsichord return only at full Florid. A held or altered dissonance, a repeated bass, a protected close, a fixed or omitted slot, a timing displacement, a defined resolution and a failed existing grip all remain protected. I retain earlier successful regular returns. When two supports are sounding, I trade four or five of the proposed strokes for a neighboring note, its principal, a neighbor in the other direction and a return. When less room remains, one key of a dyad may instead yield to a short bite just before that same key next returns. This preserves the last onset, the principal, the release and the existing harmony. I use the spelled key and existing exclusions. I avoid the sixth above a 5/3 and the fifth above a 6. A previous statement can veto a repetition with the same keys and onset pattern.

The time anchor comes from a previously proposed interior contact. The short internal divisions use the existing R092 aggregate time constants with independent, seeded asymmetry in seconds. Timing fractions, pitch checks, tolerances and choice order here are editorial hypotheses. I use the direct R117 single-key decay estimates to bound any increase in estimated time with no upper support to 1 ms and each separate role to 180 ms in the slot. This is a dry estimate. It cannot establish balance in the actual room.

I require the existing local feasibility test. On a fresh solve I hold the original clock and issued gesture/mode choices while computing new observations. All outside contacts, including their releases and fingers, must agree. The grip path and the hand across the exit must also agree. I discard the new solve on failure. The original hand remains available. There is no post-commit note edit.

## A physical example

The independent C minor exercise t5 at 68, Couperin, seed 1414132 starts with an explicit 5/3. The opening C4, E♭4 and G4 enter at 0, 70 and 115 ms. The two outer keys remain down through the following motion.

| Pitch | Finger | Start in ms | End in ms |
|---|---:|---:|---:|
| F4 | 4 | 1398 | 1486 |
| E♭4 | 3 | 1498 | 1654 |
| D4 | 2 | 1672 | 1768 |
| E♭4 | 3 | 1775 | 2294 |

The E♭4 closes on tick 1961, the same arrival already planned. This slot uses eight upper strikes, down from nine. No moment loses all estimated upper sound. The gap between onset groups can lengthen because the chord is allowed to sound. This is mechanical and temporal evidence. I have no blind judgment of the result.

## Transfer and limitations

I froze the exchange and compared ten fresh original basses in six draws each, plus all four lower amounts on the first draw of each. The 100 paired readings issued 7,067 contacts, matched all 320 literal figure requirements with at least 0.01 quarter-note overlap and kept all 21 lower-hand turns. All 40 quieter controls were identical. At Florid, 21 of 60 readings changed. Sixteen accepted double returns and five accepted a bite. Within those slots, upper attacks went from 245 to 240 and onset groups from 189 to 198. Multiple-key groups after the opening fell from 31 to 17. Exact repeated groups fell from four to three. I saw no loss in the aggregate estimate of time with any upper support. Summed per-role deficits fell by 2.728 s, although one role lost 134 ms. The mean longest upper onset gap increased from 788 to 963 ms. The ordinary bass, literal harmony and fixed timings still passed. These counts establish scope and behavior. They do not prove a listener preference.

On 80 paired first readings interleaved after warming the native R165 reader the median wall time went from 98.10 to 110.81 ms. The median paired cost was 11.00 ms, mean 8.43 ms and 95th percentile 64.27 ms. Twenty-two requests prompted 28 optional hand solves. There is at most one such extra solve per call to the ordinary conductor. A reader call can use it more than once if it conducts several hands.

The preliminary substitution with a local hand check alone changed subsequent tempo on all twelve affected development readings and changed lower contacts twice. I excluded that approach. An isolated additional bite or turn over a genuinely sparse two- or three-note onset reached no full readings among 40 short openings under the strict guards. Several such proposals would have displaced the next onset. I kept that study in `sparse170.py` and excluded it from the portable change. This leaves an open question about elegant short figures. The retained exchange requires already proposed key renewals and has no effect on simple bare attacks or explicit Off.

## Integration

In the first branch of `r122.speak122.before`, use the following for the successful window only.

```python
if chosen is not None:
    from r170 import couple170
    return couple170.propose(p, i, events, chosen)
```

After the ordinary `space127.retry` opportunity in `voice15.conduct`, invoke the dispatcher only with no replay, no earlier successful rescue and the original solved hand still in place. The shared rehearsal tests the meter proposal first. A failed audition has already spent its optional solve.

```python
if replay is None and kb.right is p:
    from r169 import bar169
    from r170 import couple170, dispatch170
    revised = dispatch170.retry(run, args, config, result, check, (bar169, couple170))
    if revised is not None:
        result, check = revised
```

The diagnostic launcher mounts the reader in memory only. For one-policy checks it wraps the existing retry call and supplies no cached assignment proof, so that proof is recomputed. The shared test uses the actual existing proof and the two-policy order above. Keep the training scripts, panels and diagnostics separate from a playback bundle.
## Joined and private checks

I tested the meter policy first and the exchange second on R165 with the in-memory hooks. Ten original basses, fixed and changing seeds and three statements from each provided 60 paired calls. For each pair I gave both policies the same actual incoming continuation. I carried the candidate's signed state to the following statement. All 192 literal checks and 6,039 contacts passed, including 15 preserved lower ornaments. Of 22 changed statements, 15 accepted a compound motion, seven a bite. Upper contacts on those hosts changed from 261 to 260. Groups of more than one key after the opening fell from 48 to 26 and exact repeated groups from 14 to four. All 22 changes replayed with the same outgoing physical state. Forty-eight more calls with changing durations in triple time provided five changed readings and preserved 128 written requirements. Neither set produced a naturally competing meter target. Only the dispatch order and lack of a second retry are established for that case.

After freezing both source files I checked the captured worker requests separately. All six chaconne and four passacaille jobs reproduced their original hashes. The exchange alone left all ten unchanged. There were no broad speaking slots in the chaconne. In each passacaille there was one speaking slot and no accepted exchange. I carried no result from these diagnostics into selection. The tests concern issued native MIDI and physical fingers, without a listening preference claim.

## Reproduction

Run the commands from the checkout. Each mounted reader needs a fresh isolated process. The callbacks in these scripts are testing fixtures and do not write the archived sources.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round170
for r in 115 120 128 161; do .venv/bin/python -IB "$D/panel170.py" "$r" normal historic; done
for setname in dev probe edge transfer; do
    .venv/bin/python -IB "$D/panel170.py" 165 normal "$setname"
    .venv/bin/python -IB "$D/panel170.py" 165 matched "$setname"
    .venv/bin/python -IB "$D/check170.py" "$setname"
done
.venv/bin/python -IB "$D/reports170.py"
.venv/bin/python -IB "$D/latency170.py" matched probe
.venv/bin/python -IB "$D/share170.py"
.venv/bin/python -IB "$D/share170.py" mixed
```

The complete comparison records are in `local/round170/`. The initial discarded unguarded trial is archived separately as `165-historic-trial.json.gz`. The later local-only option differs because the source now contains the decay checks. An independent later contour study is under `sparse/`. Neither it nor the discarded `sparse170.py` is required by the portable exchange.
