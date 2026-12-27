# Accepted input replay on R056

**All 185 native and 220 site-adapter requests played on the original delivered seeds** in the final 67eddc763680 build. Every per-request record matches the initial a27a83794f08 build, including the finger and scheduling checks. Its 14,385 native contacts represent 13 additional upper attacks versus R055. Exactly 182 native MIDI and ledger pairs and 217 full adapter responses stayed identical. The changed cases are three settings of a single D minor 12/8 input at seed 71102. The two 6/8 cases stayed unchanged.

[Final results](results.json) · [Final case comparisons](changed.json) · [Build comparison](compare.json)

[Initial ordered fingerprints](initial/results.json) · [Initial case comparisons](initial/changed.json) · [Original R055 receipts](../../round055/accepted/results.json)

| Index | Practice | Keyboard | Source contact count | Revised contact count | Changed tempo segments |
| --- | --- | --- | ---: | ---: | ---: |
| 58 | Diruta | Organ | 91 | 96 | 15 |
| 104 | Diruta | Harpsichord | 92 | 96 | 14 |
| 150 | Continuo | Harpsichord | 100 | 104 | 13 |

All three changed readings kept their written slots, planned grips, cadential labels, instrument registration and left-hand onset ticks and pitches. The left release in case 58 shifted 51 ticks later, and a subsequent left key changed from finger 1 to 3. Case 150 delayed one left release by 17 ticks. Timing and upper content both changed. This comparison cannot attribute the change to a learned pulse effect separately from the grid.

## What was checked

The [primary run](run.py) verifies the ZIP, each unpacked member, prior manifests and ordered R055 receipts. The [fixed fixtures](../../round054/accepted/reference.py) use the seed that delivered each accepted reading. Four earlier unsuccessful attempts are outside this replay. All sources passed decoded key checks, finger substitution, committed-note validation, tempo and ledger agreement. A forwarding function inside the locally loaded site adapter captured its source reading without a second solve. All 175 shared responses matched the native MIDI and projected full schedule, including hand and silence edits. The 45 palette outputs were identical to R055. The adapter returned 14,652 scheduled notes with valid bounds and no same-key overlap. The separate malformed figure failed at zero-based note 1 before reaching the reader. The [changed-case check](changed.py) repeats the three changed inputs, recovering identical candidate hashes and directly comparing archived ledgers verified against R055.

No browser, audio, server or deployment test enters this result. The primary run targets the player named by candidate.json at invocation. The detailed comparison uses the seal recorded by that run. The last script compares all records against the preserved initial run. Run in order from the repository root.

```sh
D=pretrain/round056/accepted
.venv/bin/python -IB "$D/run.py"
.venv/bin/python -IB "$D/changed.py"
.venv/bin/python -IB "$D/compare.py"
```
