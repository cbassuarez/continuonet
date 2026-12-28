"""Paired native test of suspension.entrance on the fixed practice forms.

.venv/bin/python -IB dev/practice/suspension_forms.py
Add --primary-only to run just seed 71128. No playback server required.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def physical(body):
    # _remember selects a different strain's statement and retains the hand.
    return {k: v for k, v in body.items() if k not in ("strains", "form106")}


def observe(api, spec):
    """Record every _read, including partial successes before a refused return."""
    fingerprint = api["fingerprint"]
    read, form = api["_read"], api["_form"]
    organ, reader = api["organ_return"], api["reader"]
    register, chains = organ.register, reader.chains
    order, counts = spec["form"]["order"], spec["form"]["counts"]
    requests, answers, attempts, ranks, completed = [], [], [], [], []

    def strain(c, section=False):
        assert section
        requests.append(deepcopy(c))
        attempts.append([])
        value = read(c, section=section)
        answers.append(json.loads(value))
        return value

    def attempt(*args, **kw):
        attempts[-1].append(kw["seed"])
        return chains(*args, **kw)

    def schedule(c):
        value = form(c)
        completed.append(deepcopy(value))
        return value

    def manual(notes, *args, **kw):
        answer = register(notes, *args, **kw)
        ranks.append(deepcopy(notes))
        return answer

    with patch.dict(api, _read=strain, _form=schedule), patch.object(reader, "chains", attempt), \
         patch.object(organ, "register", manual):
        result = json.loads(api["realize"](json.dumps(spec)))

    assert len(completed) == 1 and len(answers) == len(order) == len(requests)
    failed = "error" in result
    assert failed == ("error" in answers[-1])
    elapsed = 0
    notes, bass, rows = [], [], []
    for i, (c, r) in enumerate(zip(requests, answers, strict=True)):
        start = (spec["seed"] - 1 + i * 7919) % 999999 + 1
        assert c["seed"] == start and attempts[i] == list(range(start, start + len(attempts[i])))
        state = c["continuation"]["after"]
        if i:
            previous = answers[i-1]["join29"]["after"]["body"]
            assert fingerprint(state["body"]) == state["digest"]
            assert physical(state["body"]) == physical(previous)
            assert state["body"]["strains"]["heard"][order[i-1]] == previous["form106"]
        else:
            assert state is None
        row = dict(label=order[i], attempts=attempts[i], request=fingerprint(c), response=fingerprint(r))
        rows.append(row)
        if "error" in r:
            assert i == len(order)-1 and len(attempts[i]) == c["tries"]
            row.update(error=r["error"])
            break
        assert r["seed"] == attempts[i][-1]
        j = r["join29"]
        more = i + 1 < len(order)
        n = counts[i]
        assert j["keep"] == c["continuation"]["keep"] == (n if more else None)
        assert j["before"] == (state and state["digest"])
        assert j["resolved"] == (state["body"]["owed"] if state else [])
        assert j["after"]["digest"] == fingerprint(j["after"]["body"])
        assert j["after"]["body"]["closed"] == (not more)
        assert j["source"] == r["sha256"] and 0 <= j["pause_ms"] <= 80
        assert len(r["bass"]) == n + (2 if more else 0)
        assert r["variation"][0]["previous"] == order[:i].count(order[i])
        if i:
            elapsed += j["pause_ms"] / 1000
        limit = r["bass"][n] if more else r["length"]
        clipped = [[m, elapsed + on, elapsed + min(stop, limit), tag]
                   for m, on, stop, tag in r["notes"] if not more or on < limit - .01]
        assert len(clipped) == j["notes"]
        if spec["instrument"] == "organ":
            # Registration may change the upper rank only, after acceptance.
            assert [a[:3] for a in clipped] == [b[:3] for b in ranks[i]]
            clipped = ranks[i]
        bass.extend(elapsed + a for a in r["bass"][:n])
        notes.extend(clipped)
        elapsed += limit
        row.update(midi=r["sha256"], mode=j["mode"], before=j["before"], after=j["after"]["digest"],
                   keep=j["keep"], pause_ms=j["pause_ms"], contacts=j["notes"],
                   schedule=fingerprint([notes, bass, elapsed]))

    if not failed:
        proposal = completed[0]
        assert proposal["bass"] == bass and proposal["length"] == elapsed and proposal["notes"] == notes
        assert proposal["sha256"] == rows[-1]["schedule"]
        assert [s["midiSHA256"] for s in proposal["trace"]["sections"]] == [r["midi"] for r in rows]
        assert proposal["join29"]["after"] == answers[-1]["join29"]["after"]
        assert result["seed"] == spec["seed"] and result["join29"] == proposal["join29"]
        assert result["sha256"] == fingerprint([result["notes"], result["bass"], result["length"]])
        if spec["instrument"] == "viol":
            assert result["trace"]["proposalSHA256"] == proposal["sha256"]
            assert result["trace"]["instrument"] == "viol"
            assert all(0 < ((tag >> 1) & 7) <= 6 for *_, tag in result["notes"])
        else:
            assert result == proposal
    return dict(rows=rows, requests=requests, answers=answers, output=result)


def compare(api, spec, name, entrance):
    evidence = []
    control = observe(api, spec)
    with entrance(evidence):
        trial = observe(api, spec)
    assert "error" not in trial["output"], trial["output"].get("error")
    if name == "Sarabanda" and spec["seed"] == 71128:
        change, prefix = "recovered", 3
        assert "Strain B: NoReading" in control["output"]["error"]
        assert "Incompatible entrance guide" in control["output"]["error"]
        assert control["rows"][-1]["attempts"] == [94885, 94886, 94887, 94888]
        assert trial["rows"][-1]["attempts"] == [94885]
    elif name == "Sarabanda" and spec["seed"] == 71102 and control != trial:
        # A previously successful performance changes when an earlier
        # candidate becomes feasible. Retain both accepted histories.
        change, prefix = "earlier seed", 2
        assert [r["attempts"] for r in control["rows"][2:]] == [
            [86940, 86941, 86942, 86943], [94859, 94860]]
        assert [r["attempts"] for r in trial["rows"][2:]] == [[86940], [94859]]
        assert control["output"]["sha256"] != trial["output"]["sha256"]
        x, y = control["requests"][3], trial["requests"][3]
        assert x["continuation"]["after"] != y["continuation"]["after"]
        assert dict(x, continuation=None) == dict(y, continuation=None)
    else:
        change, prefix = "identical", len(control["rows"])
        assert not evidence and control == trial, (name, spec["seed"], evidence)
    if change != "identical":
        assert control["requests"][:prefix+1] == trial["requests"][:prefix+1]
        assert control["answers"][:prefix] == trial["answers"][:prefix]
        assert control["rows"][:prefix] == trial["rows"][:prefix]
        assert evidence and all(e["suffixUnchanged"] and e["motion"] for e in evidence)
    result = trial["output"]
    print(spec["seed"], spec["instrument"], name, change, result["sha256"][:12], flush=True)
    return dict(name=name, instrument=spec["instrument"], seed=spec["seed"],
                change=change, samePrefix=prefix, trial=trial["rows"], evidence=evidence,
                control=control["rows"] if change != "identical" else None,
                controlNotes=len(control["output"].get("notes", [])), controlLength=control["output"].get("length"),
                controlSHA=control["output"].get("sha256"), trialSHA=result["sha256"],
                notes=len(result["notes"]), bassEvents=len(result["bass"]), length=result["length"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary-only", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for key, value in (("ROUND", "120"), ("SPEAK", "2"), ("BOW_RHYTHM", "1")):
        actual = os.environ.setdefault("CONTINUONET_" + key, value)
        assert actual == value
    from viol_time_panel import forms, LOCAL, PIN
    import preview, form_test, slur_issued
    files, info = slur_issued.snapshot(preview, False)
    assert info["checkpoint"] == PIN
    with patch.object(preview, "snapshot", return_value=(files, info)):
        api = form_test.bridge("viol")
    import suspension
    # Use the same fixed character settings as slur_issued.py --fresh. Only
    # the realization seed and instrument vary, never the source character.
    presets = forms(api)
    tests = [(71128, "Sarabanda", k) for k in ("viol", "harpsichord", "organ")]
    tests.extend((71128, name, "viol") for name in presets if name != "Sarabanda")
    if not args.primary_only:
        tests.extend((71102, name, "viol") for name in presets)
    report = dict(session=info["session"], checkpoint=PIN, characterSeed=71102, tests=[],
                  treatment=sha256(Path(suspension.__file__).read_bytes()).hexdigest())
    out = LOCAL / "bow_slur/suspension_forms.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    for seed, name, kind in tests:
        spec = dict(presets[name], seed=seed, instrument=kind)
        report["tests"].append(compare(api, spec, name, suspension.entrance))
        out.write_text(json.dumps(report, indent=1) + "\n")
    print(out, len(tests), "pairs")


if __name__ == "__main__":
    main()
