# Prepare local listening judgments

Keep the plan, exports and results private. This tool does no fitting. Each row is one explicit judgment about the circled notes as a group. It gives no preference between two performances. Preserve its exact membership and its single rating.

## Before listening

After selecting the pre-release, choose the saved adapter directory for that session. Prepare a private catalogue before viewing any ratings. Assign each entire work or generator family to development or holdout. Include all related excerpts, alternate endings, transcriptions and variants in the same family's list. Use the editor's bass tokens with explicit durations, including any written finish. For example, a synthetic catalogue can contain

```json
[
  {"work":"study-a","split":"development","basses":["C3*4 D3*4 E3*4 F3*4","C3*4 D3*4 E3*4"]},
  {"work":"study-b","split":"holdout","basses":["E3*4 C3*4 F3*4 G3*4"]}
]
```

From the repository root, set ADAPTER to the local session directory and PLAYER to its sealed player directory. Freeze the plan and retain the printed digest with the study record.

```sh
y=.venv/bin/python
d=local/training/lasso173
"$y" -IB dev/training/prepare.py plan --lasso --catalog "$d/catalog.json" --adapter "$ADAPTER" --out "$d/plan.json"
```

Use a fresh directory for the version 2 lasso plan. The previous version 1 plans remain readable for archived structural ratings. Each plan accepts only the corresponding kind of judgment. A lasso server rejects attempts to save a rating on a structural target.

Matching ignores key, octave, figures, tempo, uniform duration scaling, instrument and seed. The planner rejects shared runs of eight bass pitches or whole shorter excerpts across families using diatonic motion. This can merge unrelated short patterns and miss distant arrangements. Check lineage manually. Unlisted shapes are excluded by default. To include improvisation on newly entered basses, use `--custom-development` when making the plan. This keeps unlisted material of at least four pitched notes together as one development work and omits close matches to held material. Check for other relationships before use. Keep reported diagnostic pieces out of fitting. The plan timestamp excludes earlier takes and marks in both partitions. Earlier matching exposure anywhere in this export also retires the whole held family. A local timestamp and file digest cannot establish absence of prior exposure elsewhere.

## After listening

Use the digest recorded before listening as PLAN_SHA. Use a new private output directory for each complete export. Replace earlier evaluations after edits or clears.

```sh
"$y" -IB dev/training/store.py export --directory "$d"
"$y" -IB dev/training/prepare.py prepare --directory "$d" --adapter "$ADAPTER" --player "$PLAYER" \
  --plan "$d/plan.json" --digest "$PLAN_SHA" --out "$d/evaluation-01"
```

The tool checks current labels against the export, revisions and retractions, pins the saved adapter files, and invokes verify.py on a temporary snapshot of the selected rows. Use only trusted local player and adapter code. The verifier reconstructs scheduled notes and targets. Playback position is the application's report, with no independent evidence of audibility or attention.

- A loop can survive Stop after every selected note has reached its release. The row then carries `targetCompleted: true` and `takeCompleted: false`. An ending additionally requires the completed take through the final scheduled release.
- The sole membership list is `target.noteIndices`, sorted zero-based indices into the issued notes for this exact take. The corresponding `selectedNotes` are the pitch, onset, release and rank tuples in that order. Apply a judgment once to the group. Every other index has zero direct feedback. Never expand by pitch, duration, time range, chord, measure, scope or instrument. Never assign independent per-note votes.
- Imported replays, comments without a grade, unreached releases, seed 531607 and superseded votes are excluded. Corrections survive. Duplicate rows or mixed revisions invalidate the export.
- Keep `holdout.jsonl` sealed until confirmation. Analyze `development.jsonl` by work and scope. The receipt records input digests and counts. An empty partition supplies no evidence.

## Review overlapping marks locally

Two loops can overlap in time with no shared notes. They stay separate. Loops that share any note index on the same verified performance are set aside together. After replay, `review/overlaps.jsonl` groups those judgments for private development review. Each preserves its exact contacts, run, revision, scope, rating and label digest. If any member belongs to a held work the whole connected group stays out of review.

Keep these groups out of independent fitting and validation counts. The receipt includes them in `overlappingOrRepeated`. Use the separate judgments to investigate a possible change or design a matched comparison. Comments stay in the private labels export. Find one by run ID, revision and target ID.

Run `.venv/bin/python -IB dev/training/test_prepare.py -v` with Node available. Tests use synthetic votes, a temporary database and a miniature synthetic reader and scheduler.
