# Changing chords and the sound after arrival

**R054 delivered 97 complete rolls and 61 endings, with two performances containing both.** The 59 endings alone preserved every preceding attack, release and finger, the lower hand and clock. All 97 rolls changed some later upper playing and timing. One requested wave removed complete support before a later cadence despite passing the native hold test.

[Locked plan](PLAN.md) · [Twelve original lines](panel.json) · [Counts](player-0be3c97ec64a.json) · [Every comparison](player-0be3c97ec64a.csv) · [Secondary measurements](player-0be3c97ec64a-effects.json)

## Single pass

Each row uses 12 lines per keyboard at the same seeds. Each cell counts an actual delivered change versus plain. All 24 plain controls played. Ordinary means no gesture options. The other rows force just the named treatment if feasible.

| Intervention | Harpsichord | Organ | What changed |
| --- | ---: | ---: | --- |
| Ordinary | 6 | 2 | Three spreads, two neighbor returns and three flourishes. Two of these readings also rolled. |
| Neighbor | 4 | 4 | Two extra upper notes after arrival |
| Spread | 11 | 12 | Free keys delayed. Same pitches and releases. |
| Flourish | 4 | 4 | Eight extra upper notes |
| Combined | 3 | 3 | Twelve or sixteen extra upper notes |
| Wave | 11 | 10 | 24 to 48 attacks over two changing bars |
| Circle | 11 | 11 | 36 to 48 attacks |
| Fan | 10 | 10 | 36 to 48 attacks |
| Arc | 10 | 10 | 36 to 48 attacks |

The 51 explicit ending declines on single passes comprised 31 with no feasible closing motion and 20 avoiding earlier finger changes. The 13 single-pass roll declines comprised eight without a candidate, one incomplete roll and four internal performance failures. Every decline matched plain MIDI and fingering. The archive truncates internal failure messages. All 318 calls returned readable, verified schedules, including the declines. The raw capture flags 22 spreads because its first diagnostic assumed three entirely fresh, ascending notes. The sealed spread may keep a tied or resolving key down. [Report code](report.py) checks the actual locked and carried notes, ascending free attacks, releases, initial attack and final ringing grip. All 29 spreads passed that check. The initial diagnostic flag remains in the CSV.

## Continuations and cuts

On six two-pass requests per arm, all six opening waves played. One automatic spread played and all six forced combined endings declined. On six first statements cut before a two-event preview, all six opening waves played. All requested crossings of the cut and all combined preview endings declined. The six ordinary openers remained plain. Reuse each actual plain incoming hand without mutation for all return contrasts. Four combined endings and three automatic endings played on the returns. All six return waves declined as incomplete. These tests measure the returned contacts concatenated with the real predecessor and pause. They do not measure carrying an active wave through a stream boundary.

## MIDI evidence

* Each schedule passed native key, substitution and MR09 checks and matched the action and assignment records. Each actual stream retained a valid cut, incoming digest, owed pitches, activity history and physical sequence. No input mutation, altered decline, changed registration or lost literal cadence motion was observed. The 306 counted motions include different treatments of the same design.
* Each rolling span matched every logged attack in the played MIDI and the retained hand. Inter-onset gaps ranged from 95.9 to 199.8 ms. At grip changes the departing note lifted 57.6 to 99.3 ms before the next attack. One automatic circle in index 8 had an intentional same-pitch repeat across its internal seam. No standalone elision played. The fixture did not explicitly request one.
* The 34 wave passages yielded 69 cells. A separate computation reconstructed every actual seeded contour from the previous four ranks, previous pitch and fitted weights. 24 of 35 new grips began with the previous final four ranks. The 21 forced single-pass waves comprised ten with four attacks per quarter, nine with six and two with eight. Direct written support from the [rank study](../rhythm/README.md) is strongest at four per quarter.
* The closing key and its two companions sounded together with the bass for at least 346 ms after the last reported attack. A spread changes placement and adds no notes. The other three endings introduced an actual neighboring pitch after the original chord and returned to the principal. None of these tests establishes the listener's preference.

## Where a new solve has costs

Each roll recomputes what follows. Across 97 altered readings all notated bass pitches and their onset ticks stayed fixed. Bass release ticks changed in 78, secondary left-hand contacts in 21 and their pitch multiset in two. Total duration changes ranged from −398 to +453 ms. In 68 readings the upper pitch multiset in at least one other slot changed. In 20 a planned grip changed. Of 138 plain bind destinations, 49 were no longer struck at the same pitch and tick, five of them wholly outside the selected passage. All 84 binds in the revised plans did land. These are changes to future plans. No committed predecessor was overwritten.

**One actual support loss** occurred on index 21, G minor organ at 71 BPM, seed 547840, two passes, wave at event zero for two bars. On the second 763, the exact crossing D entered at tick 31488 on a slot spanning ticks 28800–31680. The longest simultaneous bass and complete three-key approach with that D dropped from 539 ms to zero. The arrival still had 2643 ms of full support. The native guard checks individual pitch coverage and the crossing key. They can pass without simultaneous support. The first approach shrank from 2393 to 90 ms. A guard comparing full support with the paired plain reading would catch the second loss.

**An inherited omission** affects line 7 in D minor on both instruments, indices 14 and 15. The 763–853 before the tonic is inside the main text. The next local position is nonzero, outside the scope of ground28.written, and join29.sevenths returns no obligation. In both plain and all paired readings, A is restruck. The organ also misses the specified register and coverage. These account for 20 failures across 128 written approaches. The other 108 met the literal tests. Of these, 76 sustained both complete harmonies with the crossing pitch for 80 ms or longer. Index 21 was the sole loss against the matched plain threshold.

## Reproduce

The single process uses no seed retries, search or UI. The frozen panel excludes the 238 prior pitch-interval shapes in the [ledger](frozen.json). Each rank and assignment check reads the sealed archive. The local compressed observations exclude the model and source scores.

```sh
D=pretrain/round054/trials
P=local/round054/player-0be3c97ec64a
.venv/bin/python -IB "$D/design.py"
.venv/bin/python -IB "$D/run54.py" "$P" 30d56747d529dde914e8a90ba550fec72773cc39eaee5a1e542b2aeefaffe119
.venv/bin/python -IB "$D/report.py" "$P"
.venv/bin/python -IB "$D/effects.py" "$P"
```
