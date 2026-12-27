# R036 ordinary and dance regression

Run once in a single Python process, with one numerical thread. The reader is loaded from `local/round036/player-cda27cae649a` after checking its zip, sealed manifest and file hashes. The two input panels stay in their original locations. Only compact hashes of individual deliveries and matched groups go to ignored `local/round036/ordinary/`.

```sh
.venv/bin/python -IB pretrain/round036/ordinary/verify.py
```

- [Ordinary](ordinary.json) matched all **208 MIDI and fingering pairs** in the original order. For 196 requests R034 certified the earlier MIDI and finger hashes. The test also reconstructs the entire corresponding stock record, including pulse placement, gate probabilities, registration, masks, clock, bass and individual fingers. The other twelve had failed in the stock ledger. All fields in [R034's recovery record](../../round034/ordinary.json) agreed, including assigned finger and MIDI digests, note counts, closing signs, joins and retry counts. The current model identifier, requested styles and schools, 24,017 physical contacts, 130 closing signs and 61 cadence extensions passed verification. No ordinary request used R036's earlier preparation.
- [Dance](dance.json) matched **all 720 calls** from the [R034 comparison](../../round034/dance.py) against the same pinned R033 records. R034 had matched every record. Score geometry, MIDI, raw contacts, tempo and inputs agreed for 672 canonical readings, 40 controls and eight deterministic repeats. There were 360 calls with a diagnostic fixed clock and 360 with ordinary timing. The reference stores no finger assignments for this panel, so each current fingering underwent physical verification only. These repeated trials check preservation of previous outputs. They add no new evidence about recognizing a dance.
