"""Read-only predictor checks. --data also verifies the private rows and losses."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
import math
from pathlib import Path
from statistics import mean

import policy
from extract import HERE, Note, digest, marks, opportunities


def basic():
    study = json.loads((HERE / "checks.json").read_bytes())
    for name, expected in study["inputs"].items():
        assert digest((HERE / name).read_bytes()) == expected, name
    for file, sha in (("weights.json", study["keyboard"]["weights"]), ("clock.json", study["clock"]),
                      ("ensemble.json", study["ensemble"]["weights"])):
        assert digest((HERE / file).read_bytes()) == sha, file
    assert not study["keyboard"]["summary"]["placement_pass"]
    assert study["ensemble"]["summary"]["placement_pass"]
    assert marks(["mordent"], False) == marks(["ornamentMordent"], False) == "mordent"
    assert marks(["inverted-mordent"], False) == marks(["ornamentShortTrill"], False) == "trill"
    assert marks([], False) == "plain" and marks([], True) == "grace"
    assert marks(["ornamentMordent"], True) == "other"
    # Lully keyboard setting, observation from training only. Flank swaps
    # change the full score, never the clock-only control.
    example = (48, 1, 3, 6, 46, 50, .5, .5)
    reversed_line = (48, 1, 3, 6, 50, 46, .5, .5)
    assert policy.score(*example) != policy.score(*reversed_line)
    assert policy.clock_score(*example) == policy.clock_score(*reversed_line)
    for fn, reference in ((policy.score, .007721688842818126), (policy.clock_score, .003215534027104234),
                          (policy.ensemble_score, .041758098520232816)):
        p = fn(*example)
        assert abs(p["mordent"] - reference) < 1e-12
        assert tuple(p) == policy.CLASSES and min(p.values()) > 0 and abs(sum(p.values())-1) < 1e-12
        assert fn(*example) == p
    for bad in ((128, 1, 0, 4), (44, 0, 0, 4), (48, .5, 3, 3)):
        try:
            policy.score(*bad)
        except ValueError:
            continue
        raise AssertionError(bad)

    def note(t, d=1, k=48, s=2, seg=1, reject=""):
        return Note(Fraction(t), Fraction(t+d), k, s, 1, seg, Fraction(t % 4), Fraction(4), reject=reject)

    # A tie or hidden collision still sounds for exclusion. No invented bass
    # as a held key becomes the lowest, and no connection through a branch.
    notes = [note(0), note(1), note(2, seg=2), note(3, d=2, reject="tie"), note(4, k=55),
             note(5), note(5, k=55), note(6), note(6.5, d=.5, k=48, s=1), note(7), note(9)]
    rows = list(opportunities(notes, 2, Counter()))
    assert [r["time"] for r in rows] == ["0", "1", "2", "7", "9"]
    assert [r["x"]["nxt"] for r in rows] == [48, None, None, None, None]
    assert [r["x"]["prev"] for r in rows] == [None, 48, None, None, None]
    return study


def audit(data, study):
    raw = (data / "rows.jsonl").read_bytes()
    assert digest(raw) == study["corpus"]
    rows = [json.loads(line) for line in raw.splitlines()]
    assert Counter(r["label"] for r in rows) == study["all"]["labels"]
    assert len(rows) == len({(r["file"], r["time"]) for r in rows})
    groups, files = defaultdict(set), defaultdict(list)
    for r in rows:
        assert r["label"] == marks(r["signs"], r["grace"])
        groups[r["group"]].add(r["split"])
        files[r["file"]].append(r)
    assert all(len(splits) == 1 for splits in groups.values())
    assert len(groups) == study["all"]["groups"] and len(files) == study["all"]["files"]
    fingerprints = set()
    for items in files.values():
        first = items[0]["x"]
        shape = tuple((r["x"]["bass"]-first["bass"], round(r["x"]["duration"]/first["duration"], 5))
                      for r in items)
        assert shape not in fingerprints
        fingerprints.add(shape)
    mordents = [r for r in rows if r["split"] == "train" and r["domain"] == "keyboard"
                and r["label"] == "mordent"]
    assert all(r["signs"] == ["mordent"] and not r["grace"] for r in mordents)
    assert Counter(r["file"] for r in mordents) == {"pdmx/4150561": 7, "pdmx/5585386": 6, "pdmx/5604350": 4}
    assert min(r["x"]["bass"] for r in mordents) == 48
    assert {r["x"]["duration"] for r in mordents} == {.5, 1., 1.5}
    # Public runtime recomputes the fitted sign and family losses directly.
    for domain, fn in (("keyboard", policy.score), ("ensemble", policy.ensemble_score)):
        for split in ("dev", "test"):
            for source, info in study[domain][split].items():
                loss, family = defaultdict(list), defaultdict(list)
                sample = [r for r in rows if (r["source"], r["split"]) == (source, split)]
                for r in sample:
                    p = fn(**r["x"])
                    assert abs(sum(p.values())-1) < 1e-12 and min(p.values()) > 0
                    marked = r["label"] != "plain"
                    probability = (1-p["plain"]) if marked else p["plain"]
                    loss[r["group"]].append(-math.log(probability))
                    if marked:
                        family[r["group"]].append(-math.log(p[r["label"]]/probability))
                full = info["results"]["full"]
                assert abs(mean(map(mean, loss.values()))-full["mark"]) < 1e-12
                assert abs(mean(map(mean, family.values()))-full["family"]) < 1e-12
                print(source, split, len(sample), "attacks", len(loss), "work groups")
    print(len(rows), "distinct file/onset pairs,", len(fingerprints), "distinct reduced bass lines")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    result = basic()
    if args.data:
        audit(args.data, result)
    print("Sign predictor and extraction checks passed. Full keyboard placement remains held.")
