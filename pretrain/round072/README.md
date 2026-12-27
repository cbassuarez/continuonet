# R072 · What survives after the hand leaves

[Specification](PLAN.md) · [Implementation](traces72.py) · [Two cuts](hand/chain.json) · [Boundary checks](hand/edges.json)

R071 could keep 16 bass entries and still recall only eight events of the actual response. A physical trace may be pruned once the fingers have left a grip. R072 stores the earlier part of those 16 attacks, including the written durations, sounded bass onsets and upper contact intervals. The next call joins this small record to the recent physical trace. It counts score time for recognition and elapsed time for travel. A breath moves the next attack in real time without adding a rest to the score.

The record belongs to the same verified hand. Only a committed cut can extend it. A change in meter, an unresolved bass attack, a partial bar or an unknown observation stops the eligible suffix. Older snapshots retain only their verified reach. The [edge study](hand/edges72.py) checks two hand states under 15 perturbations each and six earlier envelopes. A checksum detects accidental changes. It does not authenticate the sender.

An initial diagnostic changed the cue in the first segment and kept the second identical. With only eight reachable entries all 32 final comparisons sounded the same. At 16, eight differed, seven on the identified return. These are development examples with the older native spelling. The [corrected panel](../round073/hand/chain-752001-32.json) uses the third heard by the editor and a new middle phrase.

The [later eviction study](../round075/hand/evict75.py) verifies every step against the full sequence. The bounded window retains up to 16 bass entries even if the physical solver has discarded all but four.
