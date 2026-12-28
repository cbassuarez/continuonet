"""Run with python -IB test_models.py PATH_TO_EXTRACTED_R183 [--native].

The optional native check modifies cached tensors in this test process only.
Run it in a fresh interpreter. Requires the sibling pinned ZIP for validation.
"""
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from zipfile import ZipFile


PIN = "83c36fb0ada0b8db32fcabeb294490c05c0130bd9c6615272fef6ae52bfca919"


def check(root):
    spec = spec_from_file_location("model_census", Path(__file__).with_name("models.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = module.audit(root)
    assert rows == module.audit(root)
    assert len(rows) == 45
    assert len({(r["path"], r["component"]) for r in rows}) == len(rows)
    totals = Counter()
    slots = Counter()
    for row in rows:
        assert 0 <= row["inactive"] <= row["count"]
        assert row["evidence"] and row["component"]
        for key in ("count", "inactive", "padding", "calibration", "table"):
            assert type(row[key]) is int and row[key] >= 0
            totals[key] += row[key]
        slots[Path(row["path"]).stem] += row["count"] + row["padding"]
    assert len(slots) == 37
    assert totals == dict(count=4096, inactive=658, padding=172, calibration=9, table=2727)
    assert sum(slots.values()) == 4268
    assert slots["route14"] == 54 and slots["space12"] == 26
    assert slots["boundary28"] == 105 and slots["carrier33"] == 0
    assert [row["path"] for row in rows if row["optional"]] == ["models/boundary28.json"]
    assert slots["interaction11"] == 69*13 and slots["late11"] == 69*9
    assert slots["pulse20"] == 26+30+19 and slots["meter12"] == (47+79)*10
    return totals


def native(root):
    # Verify every module before the optional import. Reject extra Python
    # modules. The test enables no local persistence and writes no MIDI.
    import os
    import numpy as np
    archive = root.with_suffix(".zip")
    assert sha256(archive.read_bytes()).hexdigest() == PIN
    with ZipFile(archive) as z:
        names = set(z.namelist())
        assert {p.relative_to(root).as_posix() for p in root.rglob("*.py")} == {
            n for n in names if n.endswith(".py")
        }
        for name in names:
            if not name.endswith("/"):
                assert (root / name).read_bytes() == z.read(name)
    os.chdir(root)
    sys.path.insert(0, str(root))
    import reader
    import cadence11
    import interaction11

    affected = [interaction11.load(False)[j][1] for j in (0, 2)]
    affected += [cadence11.load()["approach"][:, j] for j in (1, 6)]
    affected += [cadence11.load()["paired"][:, 6]]
    assert sum(w.size for w in affected) == 658
    before = [w.copy() for w in affected]
    approach = cadence11.load()["approach"]
    initial = approach[0, 0]
    examples = [
        dict(text="C3*4 | F3*4 | G3:4-3*4 | C3*4", meter="4/4", instrument="organ"),
        dict(text="C3*4 | D3:6*4 | E3:6*4 | F3*4 | G3:4-3*4 | C3*4",
             meter="4/4", passes=2, school="couperin"),
        dict(text="C3*2 | G2*2 | C3*2 | E3*2 | C3*2 | F3*2 | G3*2 | C3*2",
             meter="2/4", passes=2, remember={"trace": True}),
    ]

    def signatures():
        pieces = [reader.chains(**example, key="C", bpm=84, seed=426) for example in examples]
        return [(sha256(reader.verified24(piece)).hexdigest(), len(piece["actions"])) for piece in pieces]

    try:
        baseline = signatures()
        for w in affected:
            w[:] = np.random.default_rng(187).normal(size=w.shape)
        assert signatures() == baseline
        for w, original in zip(affected, before):
            w[:] = original
        approach[0, 0] += 9.
        positive = signatures()
        assert all(a[0] != b[0] for a, b in zip(baseline, positive))
        return baseline, positive
    finally:
        approach[0, 0] = initial
        for w, original in zip(affected, before):
            w[:] = original


if __name__ == "__main__":
    if not __debug__ or not sys.dont_write_bytecode or not sys.flags.isolated:
        raise SystemExit("Use python -IB with assertions enabled")

    def deny_writes(name, args):
        if name == "open" and args[2] & 3:
            raise RuntimeError("Unexpected write")

    sys.addaudithook(deny_writes)
    path = Path(sys.argv[1]).resolve()
    print(check(path))
    if "--native" in sys.argv[2:]:
        print(native(path))
