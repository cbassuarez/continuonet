# Local capture format

Run from the repository root with the four old panel references and the R039 seal present. The first command starts three independent one-thread workers. The second reads their output in one process. Both commands require assertions enabled.

```sh
.venv/bin/python -IB pretrain/round040/intent/save.py
.venv/bin/python -IB pretrain/round040/intent/inspect40.py
```

The ignored folder `local/round040/intent/` holds pairs named `{panel}-{index:02d}.pkl.gz`, for example `round028-02.pkl.gz`. Indices are zero-based within the original panel. The panel order is round028, round035, round038, round039. The local `index.json` lists paths and digests in that order. The local `slots.json` records the measured properties at each arrival. Those timings and keys are observations from generated plans.

Read only freshly generated trusted local snapshots. Pickle can execute code. Keep these objects local to this repository and interpreter environment. They are excluded from releases.

```python
from pathlib import Path
import gzip, pickle

path = Path('local/round040/intent/round028-02.pkl.gz')
with gzip.open(path, 'rb') as stream:
    pair = pickle.load(stream)
draft = pair['source']
played = pair['final']
reservation = played['round024']['ground28']
assert draft['round022']['sha256'] == reservation['source']
```

Each dictionary contains `panel`, `index`, `cfg`, `design`, `degree`, `source`, `packet`, `final`, `source_midi` and `final_midi`. Source and packet are full deep copies at entry to the original ground planner. Final is the ordinary native return. The two MIDI values are bytes. The source retains its internal round022 trace and the final retains the public round024 trace. The source snapshot comes after the earlier generation stages, including recovery if needed. Use the original packet when interpreting original omissions. Later suppressions may appear only in the returned trace.

The diagnostics use literal key-downs within a half-open slot and require exact pitch and onset agreement for projected strikes. Stored strike releases can stop at the slot boundary while the actual key stays depressed. Use the actions, assignment rows or MIDI to measure contact duration.
