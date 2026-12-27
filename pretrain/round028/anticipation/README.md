# One slot to prepare the hand

**Three of eight known refusals admit a plan preserving every transfer and a valid fallback.** This is an in-sample diagnostic. No generated alternative entered the player, training, UI or recordings.

## How the hands were pinned

[Plan](PLAN.md) · [Probe](probe.py) · [Results](results.json)

The [matched complete major request](../whole.json) used seed 470812. The other seven cases are every test fallback whose R028 log contained an earlier-finger refusal. The probe observes calls to the unmodified native guard during a single replay of each request. It checks the accepted MIDI hash and reproduces each observed refusal. Only proposals originally refused on earlier fingering can enter the search. All original failures remain recorded.

Permit an ordinary right-hand contact starting in the one bass slot immediately before the faulty approach to change finger. Pin all prior assignments and all left-hand assignments for the whole score, including releases and two-finger transfers. Pin every attack and release before the approach, the original tempo map, score, seed, registration and earlier grips. Represent transfers as overlapping fixed intervals. Solve the existing hand graph first for the fewest earlier finger changes, then fewest later edits to the offered assignment, then native pair cost. Keep native transfers in the proposed suffix fixed. Search stops above 4,096 live states or 100,000 choices per solve. Neither limit fired.

Test the proposed hand against the same guard using its new prefix as a commitment made before playback. Recheck with the original prefix as a negative control. Verify physical contacts, figures, exact key crossings, ranked motions, cadence checks and the complete finger assignment against decoded MIDI. Each offer's MIDI stays identical to the native proposal. The dual test also requires that the new prefix work on the original MIDI with every other original finger frozen. The strict test additionally requires exactly the same transfer map as the original across the entire piece. Select the first offer passing each criterion in the native order.

## Strict cases

Ticks use 960 per quarter. Durations are the smaller of the longest simultaneous runs of three ranked upper pitches, written bass and one continuous common key in the two harmonies. Each statement is measured by the [existing overlap test](../OVERLAP.md). All nine joins clear 150 ms.

| Case | Finger changes before approach | Additional withheld slots | Shorter overlap, ms | Total contacts | Appended finish |
|---|---|---|---|---|---|
| Whole, C minor, 470812 | 10560 key 77, 4→5. 11015 key 80, 5→4 | 6, 10 | 176, 1026, 793 | 89 → 80 | Same |
| Test 25, F minor, 28001 | 2712 key 63, 3→1 | None | 288, 323, 203 | 87 → 85 | Changed |
| Test 95, A minor, 28006 | 10650 key 77, 5→3 | 8, 13 | 508, 1305, 1494 | 80 → 78 | None written |

At 470812 the eligible window runs from tick 9600 through 11519. Forty-seven other commitments remain pinned. The incumbent already withheld slot 2. The strict solution takes its third native proposal and leaves exactly three upper contacts on each approach. The first proposal retains more activity, 87 contacts in all, but introduces a later transfer and changes the appended finish.

## Why the others fail

* Test 24 admits the same key 63 change as 25 and a valid fallback, but all three proposals introduce later transfers. The first has four, changes the finish and takes 82 contacts to 81.
* Tests 36 and 37 admit the key 63 change at tick 2717 for the new suffix only. Every proposal introduces future transfers. Neither has a solution compatible with the frozen original continuation. Their first proposals change the finish and take 71 contacts to 77 and 79 to 78 respectively.
* Tests 86 and 88 admit no assignment under the one-slot constraint, even allowing the offered future transfers. Release, figure and timing failures were never waived to create additional offers.

In total six proposed continuations work with their own existing future transfers. Four also permit a return to the original continuation. Three meet the strict rule above. Counts describe these selected rejections only. Reproduce from the repository root with `.venv/bin/python -IB pretrain/round028/anticipation/probe.py`.
