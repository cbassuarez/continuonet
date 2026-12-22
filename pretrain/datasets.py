"""Local-only, manifest-checked records for the continuo studies."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import sys

PLAYER = Path(__file__).resolve().parents[1] / "player"
sys.path.insert(0, str(PLAYER))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Study:
    """Read a pinned split and isolate generated models from the reference."""

    def __init__(self, script, label):
        here = Path(script).resolve().parent
        index = here / "inputs.json"
        self.index = json.loads(index.read_bytes())
        prefix = "CONTINUO_" + label + "_"
        self.data = Path(os.getenv(prefix + "DATA", here / "data")).resolve()
        self.out = Path(os.getenv(prefix + "RESULTS", here / "results")).resolve()

    def path(self, name):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(name)
        dest = self.data.joinpath(*path.parts[1:]) if path.parts[0] == "data" else self.out / path
        if dest.resolve().is_relative_to(PLAYER):
            raise ValueError("Use a study directory outside player")
        return dest

    def verify(self, name):
        path = self.path(name)
        if not path.is_file():
            raise SystemExit(f"Missing {path}. See this study's README.md for the data requirements.")
        if digest(path) != self.index["sha256"][name]:
            raise ValueError(f"Different data or checkpoint for {name}")

    def check(self, stage):
        for name in self.index["stages"][stage]:
            self.verify(name)

    def read(self, name):
        if name.startswith("data/"):
            self.verify(name)
        path = self.path(name)
        raw = path.read_bytes()
        return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)

    def write(self, name, value):
        path = self.path(name)
        if path.suffix == ".gz":
            raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            data = gzip.compress(raw.encode(), mtime=0)
        else:
            data = (json.dumps(value, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode()
        if name.startswith("data/") and name.endswith(".gz") and (
            hashlib.sha256(data).hexdigest() != self.index["sha256"][name]
        ):
            raise ValueError(f"Extracted features do not match the archived study for {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.read_bytes() == data:
            return
        with path.open("xb") as fd:
            fd.write(data)
