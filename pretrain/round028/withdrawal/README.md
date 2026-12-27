# A shorter ornament when the hand has to withdraw

[Listen to the controlled pair](LISTEN.md) · [First test](PLAN.md) · [Results](results.json) · [New exercises](CONFIRM.md) · [Confirmation](confirmation.json)

**Keep this offer out of ordinary generation.** A small ornament can return without costing the held key. The result did not repeat across keyboards and designs.

The intervention reopens the first approach the cadence solver withdrew. It leaves the other withdrawals in place. The unconstrained retry lets the ordinary selector choose. The alternative asks for the player's existing entry with a space after its prefix, if available. The trained ranker still chooses among available voices. The request for a particular exit can also change which candidates the player considers. This is one extra full proposal per condition at the same seed. Legal output must keep the accepted earlier actions with their full releases and fingers, every left-hand contact, all three lines, all exact ties, the clock and every previously passing 80 ms overlap. Require an actually played step out of the grip and back. The word “opportunities” in the JSON counts calls to the fork during retries, including speculative ones. It cannot be read as a number of separate gestures.

| Test | Reopened | Ordinary retry | Short exit | Changed later actions among successes |
|---|---:|---:|---:|---:|
| Previously selected withdrawals | 19 | 0 | 5 | 4 |
| New grounds, 96 played of 96 | 9 | 0 | 1 | 1 |

Four harpsichord requests and one organ request passed in the first test. All five came from D minor or A minor. In the fresh test, the sole success was on harpsichord in G minor with a minor fifth chord. The middle voice plays C–B♭–C. Five trials needed an earlier finger and three would have changed an earlier or left-hand contact. The threshold was a gain on each keyboard and three designs. All six total successes restored some motion to a position that had an extra pitch class before protection. None lost a prior 150 ms overlap. These are feasibility checks on synthetic grounds. They do not estimate historical practice, prove a preference or train a higher half-cadence ornament rate.

## One isolated change

In the first test, the earliest success with identical later actions is D minor, seed 28003, major A landing. Over B♭ the harpsichord keeps A4 and G5 in place. At 2.36 s a single D5 becomes D5–E5–D5. E5 enters at 2.52 s. Both readings arrive on the low A at 3.17 s. The shorter simultaneous grip lasts 436 ms after the change. The comparison holds all earlier and subsequent notes fixed. No success in the second test met that isolation criterion.

[The page](LISTEN.md) played 55 and 57 contacts through the site's own saved-take format. The [sampler comparison](sound.json) used three renders per condition. The difference peaked at 0.266 during the intervention, against 0.00000012 in the preceding passage and 0.00000021 in the repeat control. Both the original player and this one extra offline proposal are identified. Ordinary generation still uses the sealed reader. No weight, archive or site change came from this test.

## Reproduce

Start with the parent round's frozen requests, evaluated controls and local server on 8778. Run from the repository root. The confirmation checks its input and implementation digests before running. The sampler uses the existing site dependencies.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round028/withdrawal
.venv/bin/python -IB "$D/offer.py"
.venv/bin/python -IB "$D/confirm.py"
.venv/bin/python -IB "$D/audition.py"
node pretrain/round028/sound.mjs 8778 "$D"
~~~
