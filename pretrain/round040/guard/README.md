# R040 gesture and request isolation

**Eight repeated calls returned identical MIDI and bound evidence. All 187 deliberate changes were rejected.** One single-process run used player `bde17aab1ec4` and only the earlier exposed requests. [Plan](PLAN.md) · [Tests](guard.py) · [Results](results.json)

## Exposed snapshots

The test verifies all installed files against the manifest, the local index and each of 384 private snapshot hashes. The earlier R039 evidence is checked under its original field set and both original and corrected MIDI are re-encoded. The installed proposal function yielded 67 candidate contours on 59 requests. Of the remaining 325 requests, 112 lacked a selected repair, two had a prior hand intervention and 211 supplied no proposal. Every candidate matched its actual original presses, retained the third or fifth and its contour, respected the new early chord and carried root, preserved translated internal dates and satisfied timing and support constraints. A proposal alone proves no playable result.

## Installed calls

Fifteen original inputs were solved afresh. R028 #21, 28, 35, 40 and 53 and R038 #0, 16, 17, 21 and 40 were known positives. R035 #48, initially selected as a possible refusal, also played a verified gesture on slot 11, shifted 25 ticks earlier. It is counted separately. R035 #0 replaced it as a no-proposal control. R028 #2, R038 #4 and R039 #14 had proposals and retained the ordinary R039 readings. These are selected controls. They cannot estimate a success rate.

For the eleven returns, the test checks the decoded notes, keyboard, substitutions, MR09, written joins, exact earlier attacks and fingers, complete left hand, clock, other moving key, one ledger voice, stepwise finger motion, actual strikes and hearing. The eleven include eight three-contact returns, two five-contact figures and one nine-contact figure. Each received seventeen independent changes on disposable copies, covering the reference, route, original gesture, steps, fingers, translation, refusals, omission, hearing, strikes, evidence, assignment, attack, MR09, cadence pair, clock and tuning.

The development build `8cf318d7226c` accepted top-level MR09 and cadence pair changes. The final build binds both and rejects both. A malformed empty trajectory fails closed with an indexing error during encoding. The scored clock probe changes an existing tempo field and receives the normal verification error. These checks cover accidental mutation of returned data without a regenerated evidence digest.

The explicit R038 answers on R028 #21 slot 7, R038 #16 slot 5 and R028 #21 restore all played independently. Slot 0 declined and preserved R039 MIDI. A continuation and a separate cadence study excluded the automatic gesture. Four invalid requests failed. An injected local refusal at both offered slots in R028 #21 preserved the ordinary reading. A separate injected exception interrupted a live R038 #16 invitation. The instrument, request and continuation contexts were checked for reset. Calls interleaved equal and different seeds, and prior saved results still verified at the end. No parallelism, browser behavior or listening preference was tested.

## Replay

Use the installed player directory from the project root with the original private snapshots present.

```sh
.venv/bin/python -IB pretrain/round040/guard/guard.py local/round040/player-bde17aab1ec4
```
