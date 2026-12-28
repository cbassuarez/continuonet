# Prepare local listening judgments

Keep the plan, exports and results private. This tool does no fitting. Each output row is one explicit judgment on the named measure, transition or ending. It gives no preference between two performances and assigns no blame to individual notes.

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
d=local/training
"$y" -IB dev/training/prepare.py plan --catalog "$d/catalog.json" --adapter "$ADAPTER" --out "$d/plan.json"
```

Matching ignores key, octave, figures, tempo, uniform duration scaling, instrument and seed. The planner rejects shared runs of eight bass pitches or whole shorter excerpts across families using diatonic motion. This can merge unrelated short patterns and miss distant arrangements. Check lineage manually. Unlisted shapes are excluded by default. To include improvisation on newly entered basses, use `--custom-development` when making the plan. This keeps unlisted material of at least four pitched notes together as one development work and omits close matches to held material. Check for other relationships before use. Keep reported diagnostic pieces out of fitting. The plan timestamp excludes earlier takes and marks in both partitions. Earlier matching exposure anywhere in this export also retires the whole held family. A local timestamp and file digest cannot establish absence of prior exposure elsewhere.

## After listening

Use the digest recorded before listening as PLAN_SHA. Use a new private output directory for each complete export. Replace earlier evaluations after edits or clears.

```sh
"$y" -IB dev/training/store.py export --directory "$d"
"$y" -IB dev/training/prepare.py prepare --directory "$d" --adapter "$ADAPTER" --player "$PLAYER" \
  --plan "$d/plan.json" --digest "$PLAN_SHA" --out "$d/evaluation-01"
```

The tool checks current labels against the export, revisions and retractions, pins the saved adapter files, and invokes verify.py on a temporary snapshot of the selected rows. Use only trusted local player and adapter code. The verifier reconstructs scheduled notes and targets. Playback position is the application's report, with no independent evidence of audibility or attention.

- A fully heard measure or transition can survive Stop in an open repeat or finite run. The row then carries `targetCompleted: true` and `takeCompleted: false`. The end of a transition includes its arrival window. Endings require a finished and completed take through the final scheduled release.
- Imported replays, unmarked comments, unreached targets, seed 531607 and superseded votes are excluded. Current corrections survive. Duplicate rows or mixed revisions invalidate the export. Both evaluation files exclude votes with overlapping intervals on an identical schedule or repeated instrument and key windows at microsecond resolution. Similar passages may remain correlated.
- Keep `holdout.jsonl` sealed until confirmation. Analyze `development.jsonl` by work and scope. Join back to the private export by run ID, revision and target ID for context or a corrected note. Notes and scores are omitted from the output. The receipt records input digests and aggregate counts. An empty partition supplies no evidence.

## Review overlapping marks locally

A measure can be good even if the following transition is bad. The last measure and ending can also cover exactly the same seconds. Mark them independently. After replay, `review/overlaps.jsonl` preserves these related judgments together for development review. The file belongs only in the private evaluation folder.

Each line groups the connected overlaps and repeats. Each judgment retains its own work, run, revision, round, target, rating and label digest. A repeated passage in another take can connect two groups. Matching sound does not imply the same judgment. If any member belongs to a held work, the entire connected group stays out of the review file. The receipt counts review groups and judgments separately. Their counts are already included in `overlappingOrRepeated`.

Keep these groups out of individual fitting and validation counts. Use the separate scopes to investigate a possible change or design a matched comparison. A note alone stays in the original export without a good or bad label. To find a comment, match the run ID, revision and target ID in the private labels export.

Run `.venv/bin/python -IB dev/training/test_prepare.py -v` with Node available. Tests use synthetic votes, a temporary database and a miniature synthetic reader and scheduler.
