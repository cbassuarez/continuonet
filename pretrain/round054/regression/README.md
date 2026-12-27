# R054 regression against sealed R053

[Plan](PLAN.md) · [Per-case evidence](results.json) · [Earlier suite](../../round053/regression.py)

All **397 standard readings** played on both sealed readers. The R054 default preserved exact MIDI, tempo map, actions and hand assignments in 389. All 396 ordinary requests with `ending='plain'` matched R053 exactly. The remaining request, controls 12, is an explicit reference study. It matched in the normal arm and is incompatible with an additional ending instruction.

The default offered 28 links. Twenty fell back intact because the second side was unavailable. Eight delivered a repeated pitch across a bar with a measured gap of 98–100 ms before its return. All 393 retained-seventh pairs passed, and all 214 previously sounded directed motions survived. No invalid hand, missing assignment, unresolved exact motion, changed bass tick or new refusal appeared. The original 26 automatic roll cases, 17 bind interventions and 35 anticipated readings remain accounted for.

## Where the repeated key affects other parts

| Zero-based cases | Net RH attacks per reading | Arrival shift | Other change |
|---|---:|---:|---|
| stress 166, 167 | −4 | +24.530 ms | The six attacks of the event 5 strand disappear. |
| short 8, 10 | +2 | −9.212 ms | Two later attacks at unchanged pitch and tick change finger. |
| short 40, 42 | +2 | −12.784 ms | One later attack at unchanged pitch and tick changes finger. |
| short 72, 74 | +2 | −26.222 ms | The returning pitch changes from finger 2 to 3. |

All eight preserve the hand before the host note. All change the tempo at events 5–7. Even with identical lower-hand keys, fingers and ticks, elapsed time differs by up to 26.758 ms. The short readings preserve the remaining right-hand pitch sequences per event. The stress pair loses a previous figure. These are effects of choosing a new realization. For an isolated link, require a fixed clock and compare the remaining parts of both neighboring events before accepting. The report separates such costs from failed witnesses. No long roll or terminal ornament was delivered in this particular set.

## Three supplemental checks

Outside the 397, R045 case 22 reproduces the [support candidate](../support/README.md) under **both** R054 settings. B4 enters 1,014 ticks sooner with finger 5, restoring 384.565 ms of full 763 over G2. Every other action, release, finger and clock position is fixed. Cases 50 and 95 stay unchanged, including the weak landing and the moving line respectively. The plain ending instruction leaves the support repair active.

## Reproduction

Each capture validates the ZIP digest and contents and the extracted manifest before importing the reader. Inputs follow the R053 standard four panels in order, with the three supplemental jobs last. The checks compare played MIDI against the ledger, key audit, continuous fingering, joins and historical source digests. Exact per-contact comparison files remain local. The separate cancellation and return-study suite lies outside these 397. This is exposed regression evidence only.

```sh
d=pretrain/round054/regression
old=local/round053/player-6dcb41c88097
new=local/round054/player-0be3c97ec64a
pin=30d56747d529dde914e8a90ba550fec72773cc39eaee5a1e542b2aeefaffe119
.venv/bin/python -IB "$d/capture.py" "$old" old 1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525
.venv/bin/python -IB "$d/capture.py" "$new" normal "$pin"
.venv/bin/python -IB "$d/capture.py" "$new" plain "$pin"
.venv/bin/python -IB "$d/report.py" "$new" "$pin"
```
