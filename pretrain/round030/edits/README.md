# Keep the seventh through an unrelated edit

[The R029 bridge study](../../round029/edits/README.md) found five failures on two seeds. A rest or hand direction anywhere in the request disabled both the seventh check and its reserve path. [The build patch](module.py) now compares each written pair against its actual projected contacts. It exempts an occurrence only if one side loses all sound or loses its entire right hand apart from a bass octave. It counts held notes across the boundary. Missing harmony in the original reading alone gives no exemption.

The first projected schedule determines which pairs have a reserve path. Each attempted reading checks its own emitted rows again, including any clipping at the cut. The bridge's projection must be deterministic and may be called twice on that first reading. The ordinary no-projection path continues to use the entire required set. The checks for promised entrance notes, hand travel and substitutions are unchanged.

## Replay

[Results](results.json) compare sealed R029 1d47a3183c3d, the isolated change on the same files, and sealed R030 aaf652a923e2. The two patched copies of `r029/join29.py` are byte-identical.

* All five losses returned to the same source MIDI and reserve choice as the corresponding unedited controls. At tick 13440 seed 284708 keeps G3 sounding from 11520 through 15360. At tick 5760 seed 285711 keeps G4 from 3840 through 7680, where the later bare direction legitimately releases it. The minor third and other moving line pass the independent checks. These are repeated directions at two fixed seeds.
* The 43 chains produced 94 worker requests. All three runs accepted 84 jobs and refused the same ten requests. The accepted patched runs agree on every tested source, projected schedule, hand ledger, wait and obligation. All 52 untouched arrivals passed, 12 explicitly removed arrivals were counted separately and all 34 promised resolutions reached their target rank. The full timelines passed key and finger verification over 2,737 contacts including 16 finger exchanges.
* The isolated change preserved all 36 unprojected replies and all eight full-slot cadence edits byte for byte, including two refused octave edits. The sealed R030 model also carries history in its token, so its comparison uses actual schedules and ledgers. Against R029 seven accepted jobs changed, the five repairs plus two successors whose previous hand changed. Those successors no longer incur a 33 ms pause. Some refusals now list additional attempted solutions.
* [Five further reader calls](mixed.py) address the two occurrences of the same repeated ground separately, using the site filters directly. Each of four complete removals on the first occurrence left the second held and verified. A bare direction during only the second half of the first approach would reattack its seventh. The patched model refuses that case, which R029 allowed. This conservative limit applies when harmony remains on both sides.

The evidence is from the generated Python bridge and a direct reader probe. It excludes browser scheduling, audio and listening judgments.

## Run from the repository root

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round030/edits
S=$(.venv/bin/python -IB "$D/stage.py")
P=local/round030/player-aaf652a923e2
for PATH_TO_PLAYER in "$S" local/round029/player-1d47a3183c3d "$P"
do
    .venv/bin/python -IB "$D/run_test.py" "$PATH_TO_PLAYER" || exit 1
    .venv/bin/python -IB "$D/mixed.py" "$PATH_TO_PLAYER" || exit 1
done
.venv/bin/python -IB "$D/compare.py" "$S" "$P"
```

For a replacement seal, set `P` to its extracted directory containing `r030/manifest.json`. The scripts verify declared hashes and save full diagnostic reports only under `local/round030/edits`. Comparison requires the same projection module in both patched players.
