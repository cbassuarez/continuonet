# R070 · When the bass comes back

The early keyboard editions give the player a reason to remember a **moving or resting beat** over a recurring bass. A chaconne label on its own gave worse predictions. The first attempt to use the result also changed earlier fingers and lost a closing gesture. That reader stays a study. [R071](../round071/README.md) moves the decision and [R073](../round073/README.md) checks the resulting music against the score the editor actually sends.

## What was measured

[Matching](dance/PLAN.md) takes two full measures of bass, including pitches relative to the opening note and their durations. The earlier statement must start at least four bars back. The upper hand can strike on the pulse, play inside it, or hold a note across the boundary. We forecast an attack inside the corresponding pulse of the first returning bar from the previous three beats and the printed bass. Then we add the same beat last time, a beat a bar away from the match, or the dance name. Every held-out edition has unit weight. [Method](dance/FIT.md) · [Edition credits](phrase70.json) · [Full results](dance/results.json).

| Input | Held work log loss | Held composer log loss |
|---|---:|---:|
| Recent and printed bass | .4633 | .4613 |
| Also the displaced beat | .4622 | .4594 |
| Also the corresponding beat in place of the displaced beat | .3971 | .3932 |
| Corresponding beat and dance name | .4455 | .4500 |

In 3/4 there were 1,119 eligible pulses in five chaconnes and two passacailles by six composers. The match beat recent context in six works and the displaced comparison in all seven on log loss. [Removing identical two-bar upper contacts](dance/copies.json) left 720 pulses with a gain in six works. Removing all cases with the same first-bar upper rhythm, a filter requiring the answer, left 438 and reversed the advantage (.5559 to .5615). On the 99 transposed pulses alone the mean also reversed (.3729 to .3869). Recognition can transfer in pitch. These scores do not establish better prediction on that small subset.

The 732 eligible 6/8 pulses all came from one composer, with two pulses in one of the two siciliennes. No 6/8 or title-specific coefficient was added. [Precision](dance/precision.json) concerns the **change** in log odds alone. [Both fitted terms](../round071/hand/law71.json) get a separate precision audit.

[External check](dance/transfer.json) · [Restrictions and split](dance/TRANSFER.md). Of 154 earlier DCML keyboard movements inspected, 11 yielded 261 eligible triple pulses in three composers excluded from this fit. With equal composer weights the loss went from .6291 to .3463. Predicting a 90% chance of repeating the previous activity did even better there (.2269) but worse on the development dances (.5036). The two compound sources supplied eight pulses. Those external observations remain outside the fitted player. Neither personal listening reference entered any training or validation here.

## Why the first placement failed

Thirteen of [128 exploratory readings](hand/probes.json) changed. Only three marked beats changed activity. Two changes started before the decision, a required approach disappeared in one trial and a finish disappeared in another. These counts describe the old shorthand, which plays C for the earlier lone sharp on G in C minor. The later written A♭ to G comparison explicitly specifies its third. See the [spelling audit](../round073/PLAN.md) for the corrected test.

## Reproduce

Use the earlier local licensed sources and R069 archive. Commands start in the project root.

~~~sh
d=pretrain/round070
y=.venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for pass in observe70 fit70 copy70 transfer70 train70; do "$y" -IB "$d/dance/$pass.py"; done
"$y" -IB "$d/build.py"
for v in 069 070; do "$y" -IB "$d/hand/panel70.py" "$v" eight sixteen shift other; done
"$y" -IB "$d/hand/proof70.py" 070
"$y" -IB "$d/verify.py"
~~~
