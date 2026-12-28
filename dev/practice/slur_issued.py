"""Collect full native readings for the offline bass viol finger-change check.

.venv/bin/python -IB dev/practice/slur_issued.py
Add --current to keep the live checkout identity and write a separate fixture.
Each sha256 is the native receipt for [notes, bass, length].
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SESSION = "51faa8dc553e448ff78a4ab71511b18ca60c0f664582808fbf25921138d5ad52"
CHECKOUT = "4473248bf81263e3034c7f4a3213b3c2009b1ace"


def snapshot(preview, current):
    files, info = preview.snapshot()
    print("Current session", info["session"], flush=True)
    if current or info["session"] == SESSION:
        return files, info

    # A sibling research commit advanced the checkout label after the trial.
    # Replay the archived identity only if the full pin matches and ALL
    # mounted bytes except the generated metadata are identical.
    revision = preview.serve.revision

    def original(root):
        return CHECKOUT if root == preview.PLAYER else revision(root)

    with patch.object(preview.serve, "revision", original):
        reference, metadata = preview.snapshot()
    assert metadata["session"] == SESSION, "Practice files changed. Use --current for a fresh fixture."
    assert files.keys() == reference.keys()
    assert all(files[k] == reference[k] for k in files if k != "checkpoint.json")
    print("Verified archived practice files", SESSION, flush=True)
    return reference, metadata


def transitions(notes):
    """Track consecutive contacts on each course, even under a double stop."""
    prior = {}
    result = Counter()
    for m, on, off, tag in notes:
        course = (tag >> 1) & 7
        assert 1 <= course <= 6 and on < off
        last = prior.get(course)
        prior[course] = (m, on, off, tag)
        if last is None:
            result["initial"] += 1
            continue
        key, start, stop, previous = last
        gap = on - stop
        assert gap >= 0
        if off - on < .16 or stop - start < .15:
            result["short"] += 1
        elif not tag & 64:
            result["rearticulated" if gap <= .035 else "detached"] += 1
        elif key == m:
            result["same_pitch_legato"] += 1
        elif gap > .035 or (tag ^ previous) & 1:
            result["other_legato"] += 1
        else:
            result[m - key] += 1
    return result


def requests(local, forms, fresh):
    if fresh:
        for seed in (71107, 71128, 42017):
            for name, spec in forms.items():
                yield f"{seed}/{name}", str(seed), dict(spec, seed=seed), None
        return
    for name in ("whole", "compound"):
        ((spec, take),) = json.loads((local / f"window_{name}.json").read_text())
        yield name, name, spec, take
    for name, spec in forms.items():
        yield name, "forms", spec, None
    # Original short movements to include whole tones and semitones in both
    # directions. A single seed holds the requested character across levels.
    for level in (0, .25, .5, .75, 1):
        spec = dict(key="Cm", school="diruta", instrument="viol", timing="micro",
                    style="air", closing="italian", florid=level, passes=1, tries=4,
                    meter=4, seed=97613, bpm=132, text=(
                        "C3*1 D3*1 Eb3*1 D3*1 | C3*1 Bb2*1 Ab2*1 G2*1 | "
                        "C3*1 Eb3*1 D3*1 C3*1 | G2:#*2 C3*2"))
        yield f"steps-{int(level*100)}", "steps", spec, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true", help="Use the current practice session")
    parser.add_argument("--fresh", action="store_true", help="Repeat all forms at three other seeds")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions enabled to verify the practice session")
    for key, value in (("ROUND", "120"), ("SPEAK", "2"), ("BOW_RHYTHM", "1")):
        actual = os.environ.setdefault("CONTINUONET_" + key, value)
        assert actual == value, f"Expected CONTINUONET_{key}={value}"
    from viol_time_panel import LOCAL, PIN, forms
    import form_test
    import preview

    files, info = snapshot(preview, args.current)
    assert info["checkpoint"] == PIN
    with patch.object(preview, "snapshot", return_value=(files, info)):
        api = form_test.bridge("viol")
    readings = {}
    misses = {}
    counts = defaultdict(Counter)
    for name, domain, spec, original in requests(LOCAL, forms(api), args.fresh):
        assert name not in readings and spec["instrument"] == "viol"
        result = json.loads(api["realize"](json.dumps(spec)))
        if args.fresh and ("error" in result or result["seed"] != spec["seed"]):
            misses[name] = result.get("error") or f"Reader selected seed {result['seed']}"
            print(name, "unpaired", misses[name], flush=True)
            continue
        assert "error" not in result, (name, result.get("error"))
        assert result["seed"] == spec["seed"] and result["trace"]["instrument"] == "viol"
        if domain == "forms":
            assert [s["label"] for s in result["trace"]["sections"]] == spec["form"]["order"]
        if original and not args.current:
            assert result == original, name
        notes = result["notes"]
        assert result["sha256"] == api["string_player"].fingerprint(
            [notes, result["bass"], result["length"]])
        readings[name] = dict(notes=notes, sha256=result["sha256"])
        c = transitions(notes)
        counts[domain].update(c)
        counts["all"].update(c)
        print(name, len(notes), "contacts,", sum(v for k, v in c.items() if isinstance(k, int)),
              "close changes", flush=True)

    for label, c in counts.items():
        signed = {f"{k:+d}": c[k] for k in sorted(k for k in c if isinstance(k, int))}
        controls = {k: v for k, v in c.items() if isinstance(k, str)}
        print(label, sum(signed.values()), signed, controls)
    assert sum(v for k, v in counts["all"].items() if isinstance(k, int)) >= 100
    assert counts["all"].total() == sum(len(r["notes"]) for r in readings.values())
    out = LOCAL / "bow_slur"
    out.mkdir(parents=True, exist_ok=True)
    suffix = "_fresh" if args.fresh else ""
    if args.current:
        suffix += "_" + info["session"][:12]
    path = out / f"issued{suffix}.json"
    data = dict(session=info["session"], checkpoint=PIN, readings=readings)
    if args.fresh:
        assert len(readings)+len(misses) == 51
        data["misses"] = misses
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    print(path, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
