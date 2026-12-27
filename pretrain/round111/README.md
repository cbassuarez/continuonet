# R111 · Keep the same hands while testing a passage

[Scope](PLAN.md) · [Reader changes](build.py) · [Contact checks](contacts.json) · [Whole performances](receipt.json)

The player can spend a surprising amount of time checking the same two fingers. The profiled seven-request workload made 85,363 calls to the old direct verifier. A legal substitution used to rebuild the conductor for each pair. A new replay pass [shares one conductor](contact111.py) across all the split contacts. Both halves of a substitution must still fit every other occupied finger. At 1,016 ms after a release, even a full 127-semitone displacement fits the 8 ms per semitone travel rule. The equality case stays in the check. The same-finger reset and keyboard-width conditions are shorter.

[Bounded reuse](reuse111.py) keeps immutable results for the same hand, timed notes and conductor. The release search also keys on its protected contacts, cut and minimum lengths. Each request gets new mutable assignments and diagnostics. Searches with more than 192 contacts bypass reuse. The measured score shapes use the original tempo, pitches and written subdivision. Candidate order and random choices are unchanged.

## Timing and agreement

After one warm-up in each fresh process, the same seven requests ran in both orders. The earlier reader took 11.86 and 11.85 CPU seconds. The new one took 9.71 and 9.66, about 18.3% less. The full wall-clock runs including extra verification and garbage collection were 12.52 and 12.50 seconds versus 10.25 and 10.20. These are local Python measurements. Browser performance and musical preference are separate questions.

* [Contact comparisons](contacts111.py) matched on 10,240 boundary pairs, 1,200 actual finger searches and 400 constrained release decisions. Both implementations rejected all 2,200 corruptions. The tests include 25 transposed substitution cases, a changed conductor, a hand crossing, maximum leap, an omitted release and edits to returned objects.
* The entire bound record, apart from the two fields that designate and sign the new reader, matched in all seven timed cases. All 176 R110 comparison records matched except the measurement of time spent forecasting. The [400-case regression](regression.json) and [adapter checks](accepted.json) preserved the earlier MIDI, contact and response digests.
* The frozen [R110 listening examples](../round110/README.md) remain the musical reference. No fit or change to their music is intended here.

Run `build.py` and `contacts111.py` with repository Python and `-IB`. For the two orders, run `baseline111.py` with `110 ab`, `111 ab`, `111 ba` and `110 ba`. Run both R078 checks and R110 capture for reader 111 in byte mode on common and fresh. Run `verify111.py` to rebuild and compare the evidence.
