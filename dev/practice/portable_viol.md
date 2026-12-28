# Recorded bass viol inventory

Reference `4b0a54f1f7be` uses written bow bars, the rest correction and the earlier sustain softening. The [inventory](../../local/instrument_practice/portable/viol/manifest.json) gives byte counts and SHA-256 for each file relative to `/labs/continuonet/`. It contains metadata only. Recheck with `.venv/bin/python -IB dev/practice/portable_viol_manifest.py`.

| Additional resources | Files | Bytes |
| --- | ---: | ---: |
| `recorded/viol/*.flac`, 126 ordinary and 18 sul tasto | 144 | 29,293,738 |
| `recorded/viol/{manifest.json,sustain.json,sustain.wav}` | 3 | 2,301,927 |
| `practice/` Python modules and model tables | 20 | 114,719 |
| Assembled `strings.js` | 1 | 20,635 |
| Total | 168 | 31,731,019 |

**Credits.** Kristina Wolfe, [Orchidea viola da gamba 0.1](https://www.orch-idea.org/datasets/), [archive](https://www.orch-idea.org/data/db/Orchidea_VdG_0.1.zip), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Ordinary and sul tasto strokes were trimmed, looped and encoded as FLAC. The sustain extension aligns original bow segments to these strokes. Playback adjusts tuning and levels and softens a transient on one identified recording. Retain this credit and the links. Model tables have [separate DCMLab and ACoRD attribution and noncommercial terms](../../pretrain/instrument_practice/README.md#research-credits).

**Shared dependencies.** The five imported reader functions have matching definitions in R120 and R165 `87834deebbb4`. They are `figures.read`, `figures.keyinfo`, `ledger24.fingerprint`, `join29.require` and `join29.state_of`. This is a static check. A new adapter still needs the shared keyboard callback, sectional clock including pauses, signed hand history, generated course and unison indexes, worker loading, viol selection, attribution and detailed take decoding. The preview changes the shared room for keyboards too. Its seven adapter hashes are for comparison only.

Exclude R120 keyboard experiments, local plain and control copies, source WAVs, 16 unused FLACs, research captures and the separate Allemanda click trial. No installer or recording release is included.
