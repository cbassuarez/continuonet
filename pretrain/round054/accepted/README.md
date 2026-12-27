# Delivered-seed replay on R054

**All 185 native requests and 220 site-adapter requests succeeded on their delivered seeds.** The native reader emitted 14,372 contacts. The four changed MIDI files differed from R053 by one delayed upper attack at the ending in each reading. All pitches, releases, finger assignments, transfers, earlier strikes, left-hand contacts, tempo maps and structural slots stayed fixed.

[Fingerprints and checks](results.json) · [Changed and declined cases](endings.json) · [R053 baseline](../../round053/accepted.json)

| Index | Setting | Delivered seed | Delay (ms) | Full chord left to ring (ms) |
|---|---|---:|---:|---:|
| 8 | Diruta | 230571 | 323.570 | 2,624.516 |
| 14 | Santamaria | 230571 | 323.570 | 2,624.516 |
| 20 | Couperin | 230571 | 324.981 | 2,627.373 |
| 182 | Stretched exercise | 240413 | 166.249 | 3,988.851 |

The first three settings share an exercise and seed. The fourth is among ten native-only repertoire requests. The other 181 MIDI and ledger hashes matched R053, including two declined spreads at indices 2 and 26. An extra replay confirmed the four changed cases and both declines.

All 175 shared adapter responses matched the native projections after the requested hand and rest edits. The same three shared indices changed. The 45 palette responses were identical to R053. The malformed figure still failed at zero-based note 1. The test uses the checkout's pinned Python adapter without a server, browser, sampler or public deployment.

## Reproduce

Run these scripts in order from the project root. Each uses a clean process, pinned packages and the [earlier parity fixtures](../../round025/parity/check.py). Four original rejected seed attempts precede the delivered seeds and are outside this replay. Every call has exactly one try.

~~~sh
D=pretrain/round054/accepted
.venv/bin/python -IB "$D/reference.py"
.venv/bin/python -IB "$D/check.py"
.venv/bin/python -IB "$D/adapter.py"
.venv/bin/python -IB "$D/endings.py"
~~~

The [reference](reference.py) verifies the earlier native ledger and MIDI digest sequence, then regenerates all adapter fingerprints under the R053 seal. The [native run](check.py) verifies MIDI, contact projection, keyboard scan and finger assignments. The [adapter run](adapter.py) compares complete responses including registration, scheduling and pluck count. The [ending replay](endings.py) checks key identity, final fingers and exact shift. Per-case fingerprints stay under ignored `local/round054/accepted/`.
