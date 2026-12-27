# How much has ContinuoNet learned?

**R025 stores 30,920 coefficient slots under the accounting below. Blocks containing 17,484 of them reached scoring code on the 162 ordinary requests.** The figure rises to 18,164 over all three panels. This includes forecasts used for diagnostics. A coefficient can participate in a computation without changing a key, and a feature can remain zero. The strongest reason to increase the training bank is the scarcity of independent examples for specific gestures.

[Per-file census](inventory.tsv) · [Archive progression](archives.json) · [Execution evidence](parameters.json) · [Coverage by source and task](coverage.json) · [Source hashes](sources.json)

## What those numbers mean

| Checkpoint | Model assets | Numerical cells | Coefficient slots | Exact array duplicates removed | Archive in bytes |
|---|---:|---:|---:|---:|---:|
| R008 Events | 56 | 837,295 | 22,436 | 22,318 | 2,458,038 |
| R021 trial | 68 | 867,478 | 27,844 | 27,726 | Local directory |
| R022 | 72 | 870,068 | 30,285 | 30,167 | 2,758,837 |
| R023 | 73 | 870,074 | 30,291 | 30,173 | 2,712,491 |
| R024 | 79 | 870,591 | 30,724 | 30,480 | 2,764,300 |
| R025 | 82 | 871,641 | 30,920 | 30,676 | 2,789,300 |

These are separate snapshots. **All 56 R008 assets survive byte for byte in R025.** The inherited checkpoint.json in the R025 package describes an earlier R013 study. The audit reads the actual packages. The first row uses the R008 Events release, without samples. Every later row uses the specific local research checkpoint in [the audit](weights.py).

R025 unpacks to 12,012,016 bytes including code, credits, tests and data. The 82 model assets account for 8,178,397 bytes. The single donor file `models/touches.json` accounts for 4,247,669 bytes and 428,604 numerical cells. It represents 9,166 performed windows at 277 locations using 24 action labels. Archive size, uncompressed size and counts of fitted weights measure different things.

* The inventory includes the model directory, all NPZs, the pitch, timing, grace and cadence banks, and R022–R025 model JSON. Numerical cells include observations, lookup values, counts, training diagnostics and metadata. Excluded material includes JSON keys, booleans, Python constants and render samples.
* The explicit [schema](weights.py) selects predictor coefficients, biases, learned residuals and policy arrays, including held and ablation fits. It counts constrained reference columns, zeroes and the recurrent model's stored temperature. Separate fields record 462 prototype coordinates, 456 normalization statistics, eight calibration or quantization constants and 131,051 cells in selected lookup tables. Other observations and irregular banks remain in the raw count. There is no claim that an individual probability, lookup mass or donor note represents one fitted degree of freedom.
* Of 30,920 slots, 28,704 are nonzero. There are 28,407 distinct numerical values after conversion to float64, including integer quantization codes. Identical numbers can occur independently. Deduplication by block shape and values instead removes 244 slots, including a repeated pitch solution, copied lower-hand family rows and two equal scalar zeroes counted once. The 1,177 slots in `reinforced.npz` also equal exactly half the four corresponding arrays in `full.npz`. Counting these once leaves 29,499 slots under this explicit convention. Further statistical dependencies are possible.

## What the reader exercised

| Calls through R025 | Model files opened | Coefficients in those files | Coefficients in scored blocks |
|---|---:|---:|---:|
| 162 ordinary cases | 51 | 20,975 | 17,484 |
| 13 explicit study modes | 48 | 21,103 | 16,266 |
| 63 additional direct requests | 59 | 22,012 | 18,028 |
| Union | 61 | 22,148 | 18,164 |

The trace uses file-open events and the source lines that compute scores. It checks the selected model, mode, head, feature width or depth when alternatives share a line. The unit is a whole selected block. Sparse dictionaries and indexed rows may be consulted only in part. The ordinary set covers both instruments, all four practices and several amounts. All 175 previously successful seeds matched their pinned MIDI hashes, including four after the original retry. [The parity suite](../../round025/parity/parity.md) separately checks refusals and retries.

The other 63 requests come from [the listening study](../../round025/takes.json). Three R024 editorial pulse treatments require external controls and were excluded. Of 63 direct calls, 59 matched their saved MIDI. Three pulse exemplars and the upward opening differed because the saved comparisons fixed a left hand or clock externally. The trace counts the raw calls. The results concern native inference, without rendered audio or listening judgments.

* The recurrent key-history file contributes 8,857 slots. The 162 ordinary calls exercise 15,823 slots inherited from R008, 315 more from the R021 package and 1,346 from R022. These are dates of first appearance among the snapshots.
* A reported probability can be incidental. The ordinary path evaluates both the selected 923-slot cadence model and its 243-slot clock control. It also computes a 180-slot movement forecast for the report. The explicit opening study scores all four alternatives and uses a selected one. The 196 R025 coefficients appear only on additional requests. The ordinary player can also change a reading through a hand rule without any added coefficient.
* Twenty-one inventoried files were never opened in these panels. They include R008's support classifier, the large period lookup file and the earlier re-entry and bar studies. The old recall matrix is opened during initialization and superseded by a later choice model. A file absent from this trace can still serve a different entry point or an untested case.
* The 175 calls produced 13,811 contacts and 18 distinct hand/action tags. All 238 calls together yield 22 tags. A tag can cover many contours or a plain placement. Tags do not enumerate the available ornaments.

## Independent evidence and reuse

### Scores

R008's period training ledger lists 712 different files in 482 groups, 1,824 lines and 255,184 windows. It retains 927 of 2,652 candidate moving shapes. R021's training-split voice **probe** observes 27,503 rows across 799 paths in 402 groups, with 523 paths reused from R008 period training. Its separate figured-chorale scan found 35 written 9–8 windows in 28 scores. Nine held the relevant voice across the change and resolved inside. Its 140 performed ninth probes represent four places in two works, 70 takes in the same five-work performance archive.

The [R022 cadence](../../round022/cadence/README.md) and [R024 voice activity](../../round024/ornament/README.md) studies use identical source hashes and group assignments. The two eligible training sets of 94,470 broader lines and 26,805 semitone lines **are** the 121,275 R024 training observations. Changing labels and deriving 21,077 discordant pairs adds decisions on this material.

| S01 split | Groups | Files | Files seen in R008 training | Files in R021 probe training | Descending semitone lines | Sixth rising a tone | Third falling one or two semitones |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 247 | 428 | 381 | 393 | 14,671 | 783 | 2,753 |
| Development | 64 | 109 | 96 | 104 | 3,503 | 186 | 649 |
| Test | 64 | 98 | 87 | 86 | 2,695 | 132 | 483 |

The path audit normalizes three collection names and compares archive-relative paths. In **each** evaluation split every group shares at least one path with R008 training or the R021 probe. The test sixth pattern spans only 38 groups. These filters indicate opportunities for voice motion. They do not establish a Phrygian cadence, a preferred mode of arrival or greater ornament intensity. A matching path establishes prior exposure at the edition identifier level. It cannot establish identical score bytes, shared fitted targets or leakage into a particular fit. Preserve the within-study results and reserve fresh editions and works for project-wide transfer.

The [R024 keyboard census](../../round024/bank/README.md) retained 143 of 361 candidate files. Its 84 training groups supply 50,653 exposed lower attacks with only **20** signs, against 322 signs among 49,889 exposed upper attacks. The [R025 dance bank](../../round025/dances/README.md) retained 53 groups after four aliases. It trained on 36 PDMX movements and 3,894 bars across 14 attributions, with 15 external Couperin movements and two excluded ambiguous movements. Seven training IDs already occur in earlier bar credits. There are only three 3/4 passacailles, two 6/8 siciliennes and one 12/8 sicilienne. The 18 portable exemplars come from the existing bank. Title-specific claims failed.

### Performances

The ACoRD panels repeatedly use **five works, seven players, 175 takes**. Works 1–3 train, work 4 develops and work 5 tests. The same seven musicians cross these splits. Each row below asks a different question of that bank.

| Eligible unit | Train | Development | Test |
|---|---:|---:|---:|
| R008 supporting grip, with score locations | 4,031 / 190 | 1,401 / 69 | 1,568 / 80 |
| R022 movement, reclassified in R024 | 6,947 | 2,135 | 3,441 |
| R022 and R025 three fresh keys | 3,435 | 908 | 1,363 |
| R023 and R024 moving spans / eligible spans | 71 / 8,308 | 17 / 2,591 | 41 / 3,853 |
| R025 two fresh keys / those with an inner hold | 1,104 / 88 | 421 / 29 | 588 / 82 |
| R025 return comparisons / distinct score pairs | 2,688 / 95 | 375 / 15 | 824 / 30 |
| Of those, distance 8 | 168 / 6 | 0 / 0 | 0 / 0 |
| Of those, distance 16 | 131 / 5 | 0 / 0 | 62 / 2 |

The 129 moving spans occupy 91 of 457 written sites. Only six three-key training groups descend. In the 111 held-out two-key openings around a held inner key, three rise and none descend. [R025 returns](../../round025/returns/README.md) therefore warrant a controlled cue and further tests across musicians and works. No independent lag-eight evaluation exists here.

The separate [recording inventory](../../round022/gesture/inventory.json) reports 697 track hashes across 22 artist names, including 695 earlier sources. Its core training subset has 3,614 gestures from 386 tracks and 13 artists. Names, track hashes and gestures cannot establish the number of independent compositions. The stored timing bank has 2,801 acoustic groups and 85 MIDI groups.

### Gesture vocabulary and instruments

The three earlier donor libraries store 3,832 division entries, 1,790 scale paths and 1,892 flourishes. Remove 824 explicit reflections and compare the same signed step tuples across libraries. This gives **2,548 distinct contours**, or 3,741 signatures with exact normalized inter-attack durations. There are 337 contours in all three banks. The emitted vocabulary can differ with register, voice, timing and feasibility. Count the separate MR09 bank as 65 historical examples across five books, with 42 cadence examples and 23 divisions. They reduce to 59 distinct path-plus-tail tuples under their own convention.

The sample manifest stayed identical through all six snapshots. It declares **100 distinct sources**, 25 each for harpsichord pluck and release, organ 8′ and organ 4′. [The earlier PCM audit](../../round024/samples/README.md) confirmed 100 stream identities among 5,918 cached FLAC entries. It found one recorded take and one velocity layer per slot. The present audit rechecks the manifests and consumes that earlier verification record.

## Proposed next budgets

These are planning choices. They carry no guarantee of statistical power or improved listening quality.

1. **Cadences.** Freeze the 923-coefficient fit as comparator. In the [two-seed scaling sweep](../../round022/scale/README.md), development loss at that size fell from .5614 with three groups to .4635 with 25 and .3963 with 247. Repeating the three groups to full budget gave 1.5374. At 247 groups, 9,203 and 92,003 coefficients gave .3991 and .4097. First seek 64 genuinely new evaluation groups, matching the earlier test count, plus 247 new training groups for a doubled-bank contrast. Screen by work, composer, edition and interval signature across previous studies. Compare 923 and 9,203 again after expansion on unseen works and verified output.
2. **Rare labels.** Aim for 100 *positive* lower signs spread over several independent editions and composers before fitting a richer family model. At the observed rate that implies about 253,000 eligible attacks in total. Keep an unselected sample for prevalence estimation. For returns, seek at least 20 distinct score pairs **per distance in each evaluation partition** across five or more new works, with a disjoint player check. For title effects, first bring each rare meter/title cell to ten movements across multiple composers, with matched instrument roles.
3. **Instruments.** First record MIDI 67, 69 and 71 in each of the four layers. Those 12 missing roots account for 1,820 shifted layer calls in the earlier 4,827-contact demand panel. Pluck and release count separately. Then compare a genuine second take at those roots before broadening to two takes on all 112 roots. No additional sample was acquired.

## Reproduce

Run serially from the repository root with Python 3.14, NumPy and the private source records. The reader remains unchanged. Only this folder and the ignored `local/round026/scale` receive output.

```sh
.venv/bin/python -IB pretrain/round026/scale/probe.py ordinary
.venv/bin/python -IB pretrain/round026/scale/probe.py modes
.venv/bin/python -IB pretrain/round026/scale/probe.py audition
.venv/bin/python -IB pretrain/round026/scale/weights.py
.venv/bin/python -IB pretrain/round026/scale/coverage.py
```

The [probe](probe.py) uses isolated Python interpreters and one numerical thread. [The weight audit](weights.py) binds runtime witnesses to pinned source-line addresses. Inspect `local/round026/scale/blocks.tsv` for each block and the required lines. Recheck these mappings before using a different archive. [The coverage audit](coverage.py) recomputes the main score and support counts, checks selected published summaries against one another and records hashes for all source ledgers. No private music or recordings are exported.
