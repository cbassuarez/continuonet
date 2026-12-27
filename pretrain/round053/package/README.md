# R052 archive audit

**Keep R052 sealed.** For the next local build, set `compresslevel=9` explicitly on [each ZIP write](../../round025/build.py#L112), with DEFLATE and the same member order, dates and attributes. This saved 72,099 bytes (2.51%) on R052. Recompression changes the ZIP digest. Pin the new bytes separately and retain the original as the parent. R053’s own size will reflect its additional material.

| Measured payload | Bytes | Unpacked file bytes | Members |
| --- | ---: | ---: | ---: |
| R008 site ZIP | 2,320,701 | 9,698,815 | 191 |
| R052 sealed ZIP | 2,876,595 | 12,225,120 | 346 |
| R052 DEFLATE 9 trial | 2,804,496 | 12,225,120 | 346 |
| R052 best level per file | 2,804,369 | 12,225,120 | 346 |

[Verification](verify.py) confirmed all 345 manifest entries and the manifest itself against the sealed directory. Level 6 reproduced the exact original ZIP. Every trial preserved file bytes, order, timestamps, attributes and CRCs. R052 adds 160 members, changes seven Python files, retains 179 identical members and omits five old test scripts. No sample bank, MIDI files or absolute home-directory strings surfaced in the checked top-level contents.

An uncompressed ZIP wrapped in Brotli 11 reached 2,055,529 bytes in memory but would deliver a 12,262,582-byte decoded archive to the worker. It needs HTTP negotiation, fallback and memory testing. Brotli over the existing ZIP saved only 22,131 bytes. Neither option was deployed or tested over a network.

## Release and source checks

* The site's `scripts/build-continuo.py:35–45` filter omits 141 R052 members, including 68 Python modules, the manifest and exercises. Use [the complete archive validator](../../../dev/serve.py#L77) and [actual size accounting](../../../dev/serve.py#L194) for local playback. The site owns its bridge. Existing development transport changes are outside this packaging test.
* The sealed `r052/manifest.json` identifies a research build. Its inherited `README.md:1–31` describes R014 and records no approval for public release. Its `checkpoint.json` describes an earlier R013 study. Keep these historical notices and distinguish them from the current entry. `RUN-MR06.md:67–69` identifies six transcribed Schulenberg prompts in `exercises.json`. The ordinary path reads them via `r023/core.py:9` and `legacy06.py:69–71,183`. Removing them would break inference. Review the prompts and publication authorization before any public distribution.
* Keep the existing [credits and terms](../../../player/SOURCES.md), [ACoRD notice](../../../player/ACoRD-LICENSE.txt), TAVERN license, bundled ledgers and upstream contributor notices. For supplemental attribution, distinguish adapted and evaluation-only sources. A release review remains separate from this inventory.

| Supplemental material | Original records to consult |
| --- | --- |
| Semitone motion and earlier sources | [Cadence credits](../../specials/CADENCE-SOURCES.md), [R022 adaptation](../../round022/cadence/README.md) |
| Lower turns and mark ranking | [Source index](../../specials/left/sources.json), [R024 bank](../../round024/bank/README.md), [edition inventory](../../round024/bank/inventory.json) |
| Dance pulse and score editions | [R025 ledger](../../round025/dances/sources.json), [license distinctions](../../round025/dances/README.md#L113), [R027 supplement](../../round027/styles/SICILIANO.md), [R033 inventory](../../round033/inventory.json) |
| Measured performance adaptations | [Movement](../../round022/movement/README.md), [practice](../../round023/practice/README.md), [closing](../../round024/closing/README.md), [join](../../round024/join/README.md), [opening](../../round025/opening/README.md), [return](../../round025/returns/README.md), [recurrence](../../round026/sequence/README.md), [roll timing](../../round048/roll/README.md) |
| Original synthetic hand labels | [R038](../../round038/learning/README.md), [R045](../../round045/learn/README.md) |

## Reproduce

Run from the model root with the pinned site checkout next to it and R052 under local/round052. [Results](results.json) include the original hashes and compressor versions. The short run needs only Python. The full run also uses the local Brotli executable. Both print aggregate results and keep archive data in memory.

```sh
.venv/bin/python -IB pretrain/round053/package/verify.py
.venv/bin/python -IB pretrain/round053/package/verify.py --full | diff -u pretrain/round053/package/results.json -
```
