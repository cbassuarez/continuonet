# Does asking for a lower turn preserve the ordinary reading?

**Only 12 of 67 public requests isolated the turn.** On the same 39 underlying exercises, trying the identical insertion on the completed ordinary plan yielded 66 isolated turns and one unchanged refusal. The second arm is a local diagnostic. It does not define a supported public call.

| On sealed R046 | Turn sounded | Isolated | Other notes changed | Only unrelated fingers changed | Refused |
|---|---:|---:|---:|---:|---:|
| Explicit reader request | 57 | 12 | 42 among played | 3 | 10 |
| Insert on ordinary plan | 66 | 66 | 0 | 0 | 1 |

**All ten public refusals changed other notes.** Six cited crowding, four chromatic collision. Nine lost a retained-seventh join that had passed on the ordinary plan. Across the played and refused requests, 38 of 67 failed at least one such join, with 48 newly failed joins and 41 lost root holds in 193 repeated checks. Counting each ordinary reading and slot once gives 32 failed joins and 25 lost holds across 110 distinct joins. No tempo map changed.

* In R028 case 72, requesting event 11 yielded a crowded-site refusal, replaced 44 contacts with 50, and lost the tie at slot 3. The same insertion on the ordinary plan succeeded.
* In R038 case 34 at event 21, the ordinary plan was too crowded. The diagnostic declined with exact ordinary MIDI and fingers. The public call played a turn and lost two joins.
* The public and diagnostic MIDI matched in 15 cases. Three requests on R039 case 57 changed a right-hand C5 at tick 11562 from finger 3 to 4. They are excluded from the public isolated pairs.

[Every outcome and failure](sites.csv) · [Counts](counts.json) · [Earlier static screen](../bass/README.md)

## Why the reference changes

In the sealed reader, a nonempty or empty pincé request bypasses the ordinary whole-rehearsal and ordinary memory paths through `r043/rehearse43.ordinary`, `r042/memory42.ordinary` and `r029/join29.linked`. The inner `reader.py` also excludes it from `independent`, skipping the ground reservation, later hand and return planning. A turn can be locally valid on a different reference. This comparison does not apportion the individual effects of each planner.

Use the finalized ordinary plan as the immutable baseline for any future single-turn trial. Before committing, preserve all other assignments, rerun the full hand and retained-join checks, and return the unchanged plan on refusal. This panel tested whole performances without prior hands. It does not establish safety across live cuts, other studies, registration changes or sample masking.

## Reproduction

Use the existing local R039 captures and R046 archives, with no player edits. The 67 screened sites are fixed before replay. `capture.py` calls the ordinary reader once per job, makes one separate public call per site and evaluates `turn24.apply` on a separate copy of the ordinary plan. Raw schedules stay under `local/round047/contact`. The analysis verifies MIDI and assignments, the three promised strikes, unrelated contacts and fingers, bass and tempo, registration, structure, counterpoint, voicelines, and the full `join29.judge` from an empty incoming hand. A root hold means an upper key with the arrival root pitch class sounding across the join. The separate native join test also requires the exact rank and register. CSV edits count removed and added contact tuples, including changed releases.

```sh
.venv/bin/python -IB pretrain/round047/contact/capture.py 0 1
.venv/bin/python -IB pretrain/round047/contact/analyze.py
.venv/bin/python -IB pretrain/round047/contact/check.py
```

Use workers `0 2` and `1 2` instead of `0 1` to replay the two original shards. The local `pairs.json` holds 12 isolated public comparisons and `planned.json` an additional 54 from the diagnostic insertion. Each has `plain` and `turn` containing the requested configuration and the corresponding R024 take in seconds. In the diagnostic file the configuration describes the intended event and cannot regenerate the saved turn through the public reader alone. `plain_left`, `turn_left` and `next` index the relevant bass keys and following written bass in both takes. `shape` is the first-cycle bass relative to its first pitch modulo 12. All indices are zero-based. No duplicate pairs remain by either MIDI digests or complete timed notes.
