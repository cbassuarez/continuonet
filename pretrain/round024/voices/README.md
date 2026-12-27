# Which voice kept the key down?

At the two C minor half cadences, the upper G is one physical contact throughout A♭–G. The lowest of the three upper ranks moves from C to the written B♮ or B♭. The middle rank plays the ornament on F and then arrives on D. Both native readings retain C minor as the primary tonus. Earlier in each passage one ornament lands on a key shared with a different guide rank. That contact has two candidates.

The G minor repeat shows why the keyboard matters. A G held from the second statement survives three slot boundaries and changes from middle to upper rank as the other notes move. It then resolves down to F♯. Its contact has both identities in chronological order. Counting a new G when the upper rank takes over would invent a key depression. The original [plan](PLAN.md) records the failed development check that caught this.

## Portable observer

Only [voices24.py](voices24.py) ships with the ledger. The observer accepts a complete verified R023 realization, or its JSON round trip, and does no inference that changes the notes. Its output depends on `structure`, `actions`, `counterpoint`, `voicelines` and `fingering`. Bind all five when authenticating labels. This is retrospective evidence. The eventual release, final fingering, completed ornament and successful resolution are unavailable to a causal prefix model.

```python
from r024.voices.voices24 import annotate, audit
rows = annotate(p)
for action, row in zip(p["actions"], rows, strict=True):
    print(action["m"], row["voice"], row["roles"])
report = audit(p)
```

| Field | Meaning |
|---|---|
| `voice`, `voices` | A unique candidate, or null, and the full set of evidenced candidates. The written opening bass has `bass`. `v0`, `v1`, `v2` name the player's ordered upper guide ranks from the bottom. A doubled bass octave has its own physical key with no independent guide identity. |
| `status`, `path` | Assigned, ambiguous, unknown. When multiple ranks occur, pairs of slot and candidates separate changes over time from disagreement at a single slot. |
| `role`, `roles` | One headline role and all supported functions. Preparation, suspension and carry can describe the same key. An ornament on a structural pitch also supports the grip. A new bass attack remains a bass even when it spans several figures. |
| `holds` | Slots whose opening tick is strictly inside that contact. A release and reattack at the same tick cannot qualify. |
| `links` | Outgoing links to zero-based action indices. Guide links identify adjacent structural anchors, allowing detachments and intervening ornaments. Reattacks and resolutions are distinct. A resolution requires a real one- or two-semitone descent in the given register, with release and next attack exactly at the written cut. |
| `evidence` | The exact guide key, player's clipped hearing, explicitly named gesture, step, held key, matched physical assignment or other evidence. Finger identity supplies no rank. |

The player itself recovers heard lines heuristically from grip and proximity. It may disagree with its intended ornament rank. The observer compares pitch, tick and clipped duration before accepting a logged hearing. A committed gesture can start from a sounding principal, or explicitly bind to the next slot. The endpoint must actually sound. A marker named `resolution` on a note is insufficient, as the same engine marker also appears on preparatory keys. Simultaneous 9–8 and 7–6 obligations are checked separately. The resolution test is stricter than a perceptual window. A detached step remains unconfirmed under this rule. Audit warnings report unmatched evidence and `unresolved` lists unsupported written steps. The observer assumes an already verified score and performance.

## Measured results

[Checks](checks.json) pin the model, archive, observer and per-case MIDI. All nine available control hashes agreed. In 15 accepted realizations, all 859 contacts matched the decoded key, attack, release and track. A total of 111 keys spanned 129 slot boundaries. All 19 required steps had same-tick resolution evidence. The complete 5.1c accounted for 14, the G minor repeat two, the new F major study one and the supplemental double suspension two.

| Panel | Accepted / attempted | Contacts | Single | Ambiguous | Unknown | Required steps |
|---|---:|---:|---:|---:|---:|---:|
| Development | 5 / 5 | 175 | 171 | 3 | 1 | 2 |
| Register and roll controls | 6 / 6 | 207 | 204 | 0 | 3 | 0 |
| Reserved 5.1c and 3.12 presets | 2 / 2 | 435 | 433 | 2 | 0 | 14 |
| Fresh requests | 1 / 2 | 25 | 25 | 0 | 0 | 1 |
| Supplemental organ | 1 / 1 | 17 | 17 | 0 | 0 | 2 |

These are counts of decisions and contacts. The two thirds and repeat reuse one bass. The six stress runs reuse two basses. The short 3.12 is related to the full exercise. Only two new original scores yielded accepted readings, including the supplemental one. The D minor organ request at 240410 failed the native coverage test at slot 6, where F sounded for 12.5% against a 20% floor. No retry replaced it. The existing presets are reserved for this observer only. These examples cannot establish historical or human part identification.

Nearest-rank assignment disagreed with 26 single-candidate labels and would have forced a choice on five ambiguous right-hand contacts. Removing the entire voice log changed the candidate set for 143 keys and left 144 without a candidate. For 69 contacts the model's own hearing was the sole voice evidence. All four unknowns in the complete observer were left-hand octave doublings. Each of the three roll controls produced three unmatched hearing entries after the final timing edits. The observer declined those entries and retained exact structural keys. No independent reference performer supplied voice labels. A high assignment count is coverage only.

## Reproduction

From the checkout with the frozen R023 archive, extracted package and panel records in place

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round024/voices
.venv/bin/python -B "$D/check.py"
.venv/bin/python -B "$D/verify_voices.py"
```

The first command needs only the observer and Python standard library. It also checks synthetic unisons, stale annotations, missing or octave-displaced targets, reattacks and a broken double suspension. The second runs one player at a time. It checks the archive, extracted files, MIDI, JSON round trip, reordered contacts, removal of the voice log, and every physical hold and link. There are no changed weights, new listening judgments or release changes.
