# R055 delivered seeds

**185/185 native and 220/220 site responses matched R054.** The [results](results.json) preserve every MIDI, performance ledger and site-response fingerprint. All 14,372 contacts passed native checks. Four played ending spreads and two declined spreads retained their outcomes. The malformed figure still fails at zero-based note 1.

From the repository root run `.venv/bin/python -IB pretrain/round055/accepted/run.py`. The [replay](run.py) checks the archive, unpacked members and R054 parent against saved evidence. It uses the [R054 test fixtures](../../round054/accepted/README.md) and verifies the ordered fingerprints from the saved native and site-adapter responses before running R055. No R054 player calls are needed.

Each delivered seed receives one attempt. The native check decodes MIDI, compares each note and the tempo map with the performance ledger, checks repeated keys and verifies finger assignments. The site check compares the entire JSON response and checks the 175 shared cases against the native schedule after hand and rest edits. Ten repertoire cases are native only. The site adapter has 45 additional palette cases and a separate malformed-figure control. This tests the pinned Python adapter locally without running a browser, server or audio.
