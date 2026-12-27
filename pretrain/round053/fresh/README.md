# Fresh R053 cadence screen

All **64 native calls** returned verified performances. Of 32 explicit first-return requests, four added exactly one step and return. The other 28 preserved every MIDI byte and finger assignment. There were no changes outside the target, no disagreements between the reported decision and actual notes, and no missing assignments or unresolved exact motions in either arm. The [counts](summary.json) and [results](results.json) include all protected positions and controls.

| Primary key and destination | Approach | Ordinary figures at the first arrival | Clean additions on request | Declines |
|---|---|---:|---:|---:|
| C minor → G major | 763 | 2 | 0 | 4 |
| C minor → G minor | 763 | 3 | 0 | 4 |
| G minor → D major | 763 | 1 | 1 | 3 |
| E minor → B minor | 763 | 0 | 2 | 2 |
| B minor → F♯ major | 763 | 1 | 1 | 3 |
| A minor → E minor | 763 | 4 | 0 | 4 |
| D minor → A major | Simple sixth | 0 | 0 | 4 |
| A minor → E major | Rising iv–V | 4 | 0 | 4 |

All four additions were on the fifth. Case 9 gives A–B♭–A on harpsichord. Cases 13 and 15 give F♯–E–F♯ on the two keyboards. Case 18 gives C♯–D–C♯ on organ. None replaced existing activity. Of the 24 supported first arrivals, 11 already had activity, four accepted an addition, and nine had neither. Activity includes a strand or any other fresh upper attack beyond placement, spread or resolution. The final refusal reasons were an already committed line in 15 calls, an omitted site in two, two finger failures, one incompatible grip and eight unsupported arrivals.

**Timing remains a limit.** All 48 written retained-seventh joins carried the exact root and met the directed motion, principal coverage and early third checks. Seven first arrivals lacked a root or fifth at the one-fifth probe, all with existing upper activity. On the rising iv–V control, two missed the third check and one lacked a root or fifth at the probe. Every one of the 64 ordinary arrivals had more than 80 ms of full simultaneous support across the chord. Approach support was shorter in case 5 (47.9 ms) and absent as an exact simultaneous grip in the simple sixth controls 25 and 27. Neither arm changed these findings. These are timing diagnostics independent of the player's physical obligations.
## How to read the counts

The [panel](panel.json) was [locked](seal.json) before the first solve. Each of eight original written designs has two complete statements. Three go to a major fifth over a retained seventh, three to a minor fifth and two test other approaches. Each crosses both keyboards with the same two fixed seeds. One preliminary G-minor contour matched R043 and was discarded **before** freezing or testing. The final eight are distinct by the sequence of adjacent pitch differences modulo 12, compared with 230 distinct vectors recognized in 28 named earlier files. This check ignores octave changes, duration and figures. It covers the checked files only. The effective sample is eight designs and each has a single written quality. This small prospective test cannot estimate a historical ornament rate, assess audibility or isolate a causal effect of the third.

Each job calls the ordinary reader and asks separately for `answer` at the first return, with the same seed and no replacement or resampling. A clean addition must change the delivered schedule. The decoded MIDI contains three timed, stepwise, out-and-back attacks over the original host interval. Complete finger records differ by exactly one removed principal and three inserted contacts, the first and last using the original finger. The measured clock, registration, left hand, other pitches, earlier and later fingers, transfers and second join must agree. A decline requires identical MIDI and hand assignment digests. This is a native note-schedule test, with no sampler render, browser or listening test.

The independent one-fifth probe checks the complete early arrival once, separately from the amount of simultaneous coverage across the chord. The overlap durations count time when the written bass and the exact upper grip sound together. The held-seventh test checks a single crossing key, both directed upper ranks and at least 20% principal coverage. A simple sixth or rising iv–V has no such required retained seventh. Physical obligations use the reader's ledger. The study compares all keys and fingers with the ordinary reading and calls the native key audit, substitution verifier and MR09. A plain result can itself have a weak arrival.

## Replay

Use the sealed R053 archive and the original input files listed in the seal. The generation run uses one process. The first command is an optional check that refuses a different panel or list of earlier source hashes.

```sh
.venv/bin/python -IB pretrain/round053/fresh/freeze.py
.venv/bin/python -IB pretrain/round053/fresh/check.py
.venv/bin/python -IB pretrain/round053/fresh/summary.py
```
