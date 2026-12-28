# R173 · Keyboard pre-release

[Local player](http://127.0.0.1:8862/labs/continuonet/) · [Build instructions](../../release/README.md) · [Evaluation](evaluation.json)

R173 seals the [R172 reader](../round172/PLAN.md) for review. The package uses the same trained parameters and checks as its parent. The touch examples are stored in lossless columns. Earlier study entry points and six private exercise prompts are omitted. The reader runs from one archive in both the native example and the WebAssembly worker.

| Item | Value |
| --- | --- |
| Parent ZIP | `17930332b76222bc6fa1cf438285b03e1521faa91eb090478ff212122af8c747` |
| Reader checkpoint | `b1873a67075be22754548e0b1f3727e3bafb8ae581915f6f2b408413b2dd3653` |
| Packaging SHA-256 | `0d4af8a004740aeea30c7086ad02fc946c5d4db54ae3f032d18cf38e9b6d602c` |
| Keyboard bridge | `97b41e28bcb60fe7b3bf0c25f112e1046dd4a4a100c6398cec82de739ba10291` |
| Local directory | `local/round173/player-b1873a67075b` |
| Archive | 448 members, 2,645,798 bytes |

## Checks

The catalogue comparison used all 39 presets, harpsichord and organ, and seeds 71102 and 71107. Both readers agreed on all 156 outcomes. The 155 successful readings matched across 27,473 key contacts and saved replays at the lab's 5 ms resolution. Both declined Siciliana on organ at 71107. These are packaging checks on familiar material. No listening preference or independent test of musical quality follows.

The parent passed 185 native and 220 adapter checks. Of 400 older direction and sustain checks, 399 passed. In stress-164 a literal harmony on D changed how the upper voice reaches an interior B4. It descends from C♯5 instead of rising from A♯4. The final G3–F♯3 half cadence survived. The main preparation panel recovered 23 of 26 previously refused readings and preserved the ten accepted ones.

The Siciliana refusal comes from the transition to section B. The previous section plans to carry a D5. The next unfigured F requires a literal triad, and that D cannot be kept. This pre-release preserves the refusal. Test a correction before publication.

All 23 figure and notation checks passed. The staged site passed 34 Chrome checks including keyboard tuning, entry, responsive layout, both reference performances, shares, offline reload and prior-round playback. The test kept clipboard and short-link operations local. The reference hashes were regenerated through the sealed native reader. A short counted bass now arrives as a single verified reading. A longer test requires all four sections and their incoming hand records. Suppressing every subsequent worker response must finish the committed notes and offer a restart. These checks replace the earlier expectations of always splitting a short piece and silently repeating an opening after losing the worker.

The private trainer passed a separate temporary-database test. Nine synthetic marks survived export. Of these, five had independent windows and four were set aside. An old and new appearance of the same bar kept distinct opposite marks during live playback and after reopening. No listener marks, recordings or personal data are included here.

Set `PARENT=172` and `ROUND=173` in the [reproduction commands](../../release/README.md). Use a fresh staging directory to compare with this record. [The site manifest](release.json) lists the changed assets only. The Hub and site are separate publication steps following review.

## Listening

The [local trainer](../../dev/training/README.md) keeps notes and corrections in ignored storage. Each click follows the playing that supplied the displayed notes. Earlier interface tests are outside this round's data collection. Keep the full work together when comparing changes. Do not train on the held examples or use single-take votes to infer a preferred replacement.
