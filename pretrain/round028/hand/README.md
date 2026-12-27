# A different finger before a different rhythm

**Ready for the ordinary experimental reader.** [hand28.py](hand28.py) is the only new runtime file. It keeps the existing R027 wait and physical verifier as dependencies. It found five same-note improvements on 96 new ordinary repeated readings. Two additional same-note improvements occurred in a separate targeted marked-clause panel. Every improved assignment preserves the exact MIDI, every held note, the entire earlier hand, all left-hand contacts and all substitutions.

## Where to call it

Inside the existing reader lock, after both the cadence and explicit clause planners, before removing round022. Use the packet returned by initial. Keep dedicated studies, manual breath, interventions and overrides on their own paths. The caller owns those exclusions since several live outside the packet.

```python
from r028.hand import hand28
p = hand28.plan(p, packet, respond, clauses=marked, allow_wait=not ground_obligation)
```

Pass the actual explicit start indices. Repeated statements are recognized from cycle changes and complete matching written slots, including figure components. A new local index at the appended finish is insufficient. The timing branch already excludes explicit clause requests. Disable it for a separate ground obligation or any request that may not be replayed with R027's original solver. The optional keyword `report=log` records outcomes, including refusals. A performance change carries `hand28` in the trace. The inherited `changed` remains a MIDI indicator. A new fingering alone changes the ledger fingerprint while preserving the original MIDI digest.

The candidate is frozen at SHA-256 `944d3543b6d6af420948c3bc0c488e678b097bd2029fdb7f70b0a60ced18d07f`. The archive, worker, site and shared reader were untouched. All tests here use the private Python path.

## How the choice works

The planner starts with the provisional solved hand, before playback. It uses the existing under-10-ms right-hand warning. For each true boundary it first considers incoming attacks in the first 120 ms, then the rest of that bass, then at most one following bass without crossing another marked start. A dynamic program retains only fingers still relevant to future constraints. It pins every earlier finger, every transfer including both overlapping segments, and every left-hand assignment. Within a window it first minimizes changed fingers, then native pair cost and finger bias. All original attack/release constraints remain. The target must gain at least 10 measured milliseconds. An absent measurement never counts as relief. A newly tight join, reduced clearance on an already tight join, lost held key or unverified assignment vetoes the offer.

If no finger solution passes, and the first written return also meets the R027 free-hand criteria, the planner can try the inherited wait. One bounded reader decision can change at most one boundary. A search cap or failed comparison cannot authorize a timing fallback. The earlier [wait study](../../round027/travel/README.md) explains why this remains a mechanical clearance decision. No listening preference was inferred.

The measured margin concerns movements between bass events. Using a different finger can replace a very recent predecessor with an older one, so a gain of several hundred milliseconds need not represent comparable physical relaxation. The decision protects the minimum at later joins. It need not preserve each individual reserve. At seed 27106 a new crossing has 9.21 ms at a later join where the minimum is unchanged at 4.68 ms. [Decision record](DECISIONS.md) explains that choice. Five later measured minima fell across the entire run. All five stayed above 118 ms. No later tight minimum fell.

## What changed

[Plan](PLAN.md) · [Frozen confirmation](CONFIRM.md) · [New requests](frozen.json) · [Follow-up protocol](CLAUSES.md) · [Readback](checks.json)

| Panel | Readings | Tight joins / all | Same-note improvements | Verified waits |
|---|---:|---:|---:|---:|
| [Prior R027 panel](old.json) | 76 | 19 / 77 | 1 | 5 |
| [New closed grounds](new.json) | 48 | 12 / 96 | 2 | 0 |
| New open grounds | 48 | 14 / 96 | 3 | 0 |
| Initial explicit clauses | 16 | 1 / 16 | 0 | 0 |
| [Additional marked clauses](clauses.json) | 24 | 5 / 24 | 2 | 0 |

All 212 played. No new decline or verifier error occurred. The five earlier waits reproduced the opt-in R027 bytes. Two prior and two new attempted waits changed other contacts and were rejected. No new score demonstrated an additional wait. The five changes at ordinary written returns came from four of 24 original designs. Two occurred on the third statement. The 16 initial marked tests supplied just one warning. The separate 24-case follow-up uses some related beginnings and reused difficult seeds. It yielded one improvement on each keyboard. These are engineering opportunities, not prevalence estimates.

Across the seven new assignment improvements the independent check held 180 earlier right-hand contacts, 128 left-hand contacts and two substitutions fixed. Three transitions sustained a key, twice in an inner voice. At the C major `down` return, seed 28012, the G already under the middle finger stays down while E uses finger two in place of the thumb. The clearance rose from 2.04 to 496.86 ms. The bass, directed resolution and every onset and release agree.

All eight actual finger changes across both rounds of evidence needed only entry contacts. A separate hand-only fixture under [check28.py](check28.py) retained three keys and enumerated all 25 combinations for two successive attacks. Exactly one assignment passed the improvement condition. It required swapping fingers 2 and 3 on **both** future attacks. The short search correctly failed. The wider search found it. That fixture verifies capability without supplying a new musical observation.

## Interior and terminal preparation

These are independent dry runs on each original reading, excluding targets already marked or automatically eligible. The approach is the player's recorded cadential approach event. Preparation is the preceding bass. Each trial starts again from the original hand. A turnaround here has a destination at a marked start or return. No interior request changed the player's ordinary policy.

| Location | Preparation improvements / tight / examined | Approach improvements / tight / examined |
|---|---:|---:|
| Other interior | 0 / 7 / 71 | 0 / 36 / 123 |
| Turnaround | 1 / 15 / 119 | 0 / 34 / 119 |
| Terminal | 5 / 28 / 211 | 6 / 46 / 211 |

One terminal preparation needed contacts beyond the initial 120 ms. This evidence gives no reason to treat interior cadential preparation as an automatic clause start. The prior guard therefore remains in force. A search refusal only concerns these windows, preserved transfers and minimum clearances.

## Reproduction

Use the sealed local/round027/player-649a11f52f6e and the original R027 test records. The scripts verify every manifest entry and both frozen panels. [Source credits](../../../player/SOURCES.md) and [license](../../../player/ACoRD-LICENSE.txt) apply. Only original exercises were used.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round028/hand
mkdir -p local/round028/hand
.venv/bin/python -IB "$D/evaluate.py" old
.venv/bin/python -IB "$D/designs.py"
.venv/bin/python -IB "$D/evaluate.py" new
.venv/bin/python -IB "$D/clauses.py" freeze
.venv/bin/python -IB "$D/clauses.py" run
.venv/bin/python -IB "$D/check28.py"
```
