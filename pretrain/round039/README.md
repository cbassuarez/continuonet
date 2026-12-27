# R039 · Let the finger stay down

[Local comparison player](http://127.0.0.1:8788/labs/continuonet/) · [R038 turn study](../round038/README.md) · [Plan](PLAN.md) · [Verification](receipt.json)

**Nine additional readings got every arrival right on 96 new exercises.** In the changed readings a key was already sounding well before the approach. Its attack was outside the search window, so the earlier model protected its release too. When the hand can keep exactly that finger on the same key through the bass change, R039 lets it stay down. The ordinary solver still has first choice. A tradeoff remains. The nine changed readings lost 89 right-hand attacks in total.

## Listen

Start with E minor on the organ. Follow B3 from **2.90 seconds**. The original thumb lifts around 7.19. In the new reading the same thumb continues through C3 falling to B2 at 7.25 and stays down until about 8.65. The other voices can therefore arrive on D♯ or D and F♯ in the intended octaves. Each comparison keeps the full left hand and clock. After the preparation starts, the right hand can make other choices, including a different number of attacks later in the piece.

| Primary key and bass arrival | R038 | R039 |
|---|---|---|
| E minor, B major, organ | [Lift](http://127.0.0.1:8788/listen/hold39-em-organ-major-before) | [Hold](http://127.0.0.1:8788/listen/hold39-em-organ-major-after) |
| E minor, B minor, organ | [Lift](http://127.0.0.1:8788/listen/hold39-em-organ-minor-before) | [Hold](http://127.0.0.1:8788/listen/hold39-em-organ-minor-after) |
| E minor, B major, harpsichord | [Lift](http://127.0.0.1:8788/listen/hold39-em-harpsichord-major-before) | [Hold](http://127.0.0.1:8788/listen/hold39-em-harpsichord-major-after) |
| E minor, B minor, harpsichord | [Lift](http://127.0.0.1:8788/listen/hold39-em-harpsichord-minor-before) | [Hold](http://127.0.0.1:8788/listen/hold39-em-harpsichord-minor-after) |
| C minor, G minor, organ | [Release at arrival](http://127.0.0.1:8788/listen/hold39-cm-organ-minor-before) | [Hold](http://127.0.0.1:8788/listen/hold39-cm-organ-minor-after) |
| C minor, G minor, harpsichord | [Earlier lift](http://127.0.0.1:8788/listen/hold39-cm-harpsichord-minor-before) | [Hold](http://127.0.0.1:8788/listen/hold39-cm-harpsichord-minor-after) |

The last two use the new C minor exercise at seed 39127. Listen to A♭2 falling to G2 on the second statement, about **17.5 seconds** in. A G4 already sounding around 13.5 stays down until about 20.7. B♭ confirms the minor inflection. The earlier reading on organ released G exactly on the bass attack. That gave no continuous key across the join. The organ and harpsichord have different decays, so the surrounding attacks may be more conspicuous than the change of release.

## What the hand can change

The [original diagnosis](failures/README.md) found that all 36 proposals for 13 incomplete readings already corrected their cadence notes. The prefix guard rejected them. Moving the decision point earlier could recover twelve cases at a cost of rewriting more earlier playing. The narrower [decision](hold39.py) keeps the original preparation boundary. It considers the same proposals in the same order, only when the original solver and its one-chord lookback have both failed.

Require a single changed earlier action, a right-hand key in the correct register already down at the approach, still sounding at the first fifth of the approach, and formerly released by the join. Keep its attack, identity and finger. Disallow a transfer on this key. Only its release and final covered bass event can change. Require a longer hold through the first fifth of the destination. The original registers, exact rank motions, left hand, finger transfers, key reset, clock and every other earlier release remain protected. The [independent audit](guard/README.md) rejected 54 corruptions. None of the six corrected pilot readings had a real earlier transfer, which limits that evidence.

The [trial](trial.py) installs that decision into the native reservation proof. No new performance seed or external editing is involved. This is a physical constraint on existing proposals. No new weights were fitted. Ongoing performance uses the earlier continuation rules because past notes may already have been heard.

## Results

| Source | Entirely correct in R038 | Entirely correct in R039 | Correct joins in R038 | Correct joins in R039 |
|---|---:|---:|---:|---:|
| R028, exposed | 82/96 | 84/96 | 219/240 | 222/240 |
| R035, exposed | 94/96 | 94/96 | 238/240 | 238/240 |
| R038, exposed | 83/96 | 89/96 | 224/240 | 230/240 |
| R039, frozen before inference | 66/96 | 75/96 | 243/288 | 256/288 |

The [earlier panels](replay.json) and the [new panel](transfer/README.md) are distinct. Two keyboards, two qualities, tempo, seeds and repeated statements mean the counts contain related evidence. The new panel used twelve designs with matched opportunities to hold the pitch. Five designs improved. Nine gains were at returns, four before a separate ending. The 87 other requests preserved every MIDI byte and finger. Twenty-one requests still miss at least one written obligation. All 96 produced playable notes.

The [activity audit](activity/README.md) found that all 35 reserved arrivals across the seventeen changed readings had only the two moving attacks above the held root. Four later arrivals had previously been correct and ornamented. On the fresh nine, [optional replacement](transfer/restore.json) restored eight attacks, all on one design. [Reserving fewer approaches](selection/README.md) restores some activity but can lose a later cadence. Another [isolated study](octave/README.md) retained a planned left-hand octave in one G minor case. Neither experiment changed the sealed reader.

## Listening and regression checks

The [worker](worker.json) regenerated the six R039 readings from their original requests. All 182 [links](routes.json) resolve, including the previous 170 unchanged saved addresses. Each of the twelve comparison performances reached its marked staff position and lit keys in the ordinary interface. [Repeated sampler renders](sound.json) measured a difference in all six windows, well above the replay noise. Other upper notes in those windows can change, so this establishes an audible signal difference for the pair and cannot attribute it solely to one longer key. Listener preference remains open.

The [continuation comparison](continuity.json) checked all 17 changed readings under projected first statements, the next request from each open hand, and a full explicit transport request. All 51 results, including 4,335 committed contacts, agreed across the two checkpoints. [Ordinary regression](accepted.json) retained all 185 direct and 220 bridge responses at the previously delivered seeds, with the same [retry difference](parity.json) as R038.

## Reproduce

Use the local R038 archive and earlier panels. Run the commands in the [transfer](transfer/README.md), [guard](guard/README.md), [failure analysis](failures/README.md), [activity](activity/README.md), [selection](selection/README.md) and [octave](octave/README.md) reports for those results. The release and public site are unchanged.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round039
.venv/bin/python -IB "$D/trial.py"
player=$(.venv/bin/python -IB "$D/build.py")
.venv/bin/python -IB "$D/replay.py"
# The fresh transfer capture and counts must precede the continuity and selection comparisons.
.venv/bin/python -IB "$D/continuity.py"
.venv/bin/python -IB "$D/selection/measure.py"
.venv/bin/python -IB pretrain/round026/check.py "$player" "$D"
# Historical retry comparison returns 1 at the known descending tetrachord seed.
.venv/bin/python -IB pretrain/round025/parity/check.py "$player"
.venv/bin/python -IB pretrain/round034/accepted.py "$player" "$D"
.venv/bin/python -IB "$D/auditions.py"
node pretrain/round024/pack.mjs "$player"
node "$D/links.mjs" "$player"
.venv/bin/python -B dev/check_server.py "$player"
.venv/bin/python -B dev/serve.py --whole --port 8788 --player "$player" --takes local/round039/links.json
~~~

In another terminal run

~~~sh
D=pretrain/round039
node pretrain/round028/worker.mjs 8788 "$D"
node "$D/routes.mjs" 8788
node pretrain/round028/sound.mjs 8788 "$D"
.venv/bin/python -IB "$D/receipt.py" local/round039/player-4229d35dfbfe
~~~
