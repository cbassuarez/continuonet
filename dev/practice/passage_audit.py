"""Audit single-line movement on two fixed inputs after the final bridge call.

CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/passage_audit.py --label r115
.venv/bin/python -IB dev/practice/passage_audit.py --vanilla 117 --label r117
.venv/bin/python -IB dev/practice/passage_audit.py --vanilla 117 --passaggi --against r117 --label smoke
Run each reader in a fresh process. The panel checks issued key contacts, not audio.
"""
import argparse
from contextlib import nullcontext
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import statistics
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT / "local/instrument_practice"
STUDY = ROOT / "pretrain/instrument_practice"
sys.path[:0] = [str(HERE), str(HERE.parent)]
from leonarda_hand_audit import SITE, bridge, request

SEEDS = (71111, 71107, 71128, 42017)
LEVELS = (.5, .75, 1)


def cases():
    opening = request()
    # New exercise. The second window includes an isolated double whole, two
    # shorter pairs and moving whole-note basses. Leave the close outside both.
    slow = dict(opening, key="C", bpm=46, text=(
        "C3*4 | G2:6*2 A2*2 | F3:53*8 | D3:6*4 | G2:7*2 C3*2 | "
        "A2*4 | G2:4-3*4 | C3*4"))
    return {"pedal": (opening, 5), "changing": (slow, 8)}


def load(vanilla, *, use_passaggi=False):
    if use_passaggi and vanilla != 117:
        raise ValueError("--passaggi requires --vanilla 117")
    if vanilla:
        import serve
        pin = json.loads((ROOT / f"pretrain/round{vanilla}/candidate.json").read_text())
        player = ROOT / f"local/round{vanilla}" / pin["source"]
        files, adapter, info = serve.snapshot(SITE, player, None, whole=True)
        assert adapter is None and info["checkpoint"] == pin["checkpoint"]
        if use_passaggi:
            sys.path.insert(0, str(STUDY))
        sys.path.insert(0, str(player))
        os.chdir(player)
        api = {}
        exec(files["bridge.py"], api)
    else:
        import preview
        # Use the same practice snapshot to identify the session and run it.
        snapshot = preview.snapshot()
        _, info = snapshot
        with patch.object(preview, "snapshot", return_value=snapshot):
            api = bridge()
    meta = {k: info[k] for k in ("session", "checkpoint")}
    if use_passaggi:
        import passaggi
        assert passaggi.reader is api["reader"]
        assert Path(passaggi.__file__).resolve() == STUDY / "passaggi.py"
        api["_audit_policy"] = passaggi.policy
        meta["passaggi"] = {k: sha256((STUDY / k).read_bytes()).hexdigest()
                            for k in ("passaggi.py", "passaggio_model.json", "cell_timing.json")}
    return api, meta


def capture(api, spec):
    import assess10, figcheck, figures, keyaudit, record, substitution15
    reader = api["reader"]
    read, plans = reader.chains, []

    def observe(**kw):
        p = read(**kw)
        plans.append(p)
        return p

    policy = api.get("_audit_policy", nullcontext)
    with patch.object(reader, "chains", observe), policy(spec["florid"]):
        result = json.loads(api["realize"](json.dumps(spec)))
    if "error" in result:
        raise ValueError(result["error"])
    # Use only the emitted performance. A proposal can be accepted by chains
    # and then rejected by the bridge in favor of a different realization.
    p = plans[-1]
    midi = assess10.encode(p)
    assert sha256(midi).hexdigest() == result["sha256"]
    raw = keyaudit.decode(midi)
    keys = keyaudit.scan(*raw)
    assert keys["passed"], keys["violations"][:2]
    rows = p["fingering"]["assignments"]
    assert substitution15.verify(*raw, rows)
    meter = spec["meter"]
    quarters = 4 * float(Fraction(meter)) if isinstance(meter, str) and "/" in meter else meter
    written = figures.read(spec["text"], spec["key"], quarters)
    assert p["bass"] == written["events"]
    assert [(m, t) for t, _, m, tr in raw[0] if tr == 0] == [
        (m, round(q * raw[2])) for m, q, _, _ in p["bass"]]
    marks = figcheck.check(spec["text"], p["sig"], p["events"], .01)
    assert marks["bass"]["pitches_and_onsets_match"] and not marks["misses"], marks["misses"]
    at = record.clock(p)[1]
    assert result["bass"] == [at(q) for _, q, _, _ in p["bass"]]
    index = {(r["tick"], r["pitch"], r["hand"]): r for r in rows}
    assert len(index) == len(rows) == len(result["notes"]) and raw[2] == 960
    contacts = []
    for a, (m, on, off, _) in zip(p["actions"], result["notes"], strict=True):
        r = index[round(a["on"] * 960), m, a["hand"]]
        assert a["m"] == m and round(a["end"] * 960) == r["end"]
        assert (on, off) == (at(r["tick"] / 960), at(r["end"] / 960))
        contacts.append(dict(m=m, hand=a["hand"], tick=r["tick"], end=r["end"],
                             on=on, off=off, track=r["track"], kind=a["kind"]))
    return dict(played=result["seed"], sha256=result["sha256"], verified=len(rows),
                transfers=sum("transfer" in x for x in rows), figures=marks["hits"],
                bass=result["bass"], score=p["bass"], contacts=contacts)



def measure(contacts, begin, stop):
    """Count timing patterns without consulting the player's ornament labels.

    A phrase here has at least four consecutive single RH attacks on at least
    three pitches. Neighbouring attacks are 60–750 ms apart, no more than .60
    quarter apart, and the previous key releases within 180 ms of the next
    attack. Allow intervals up to a fourth in connected lines, at most two
    semitones for strict runs. Two-note trills stay separate. These are
    diagnostics for this panel, not definitions of historical passaggi.
    """
    right = sorted((x for x in contacts if x["hand"] == "R"
                    and x["on"] < stop and x["off"] > begin), key=lambda x: x["tick"])
    groups = {}
    clusters = []
    empty, edge = [], begin
    for x in right:
        if x["on"] >= begin:
            groups.setdefault(x["tick"], []).append(x)
            if not clusters or x["on"] - clusters[-1][0]["on"] >= .06:
                clusters.append([])
            clusters[-1].append(x)
        empty.append(max(0., x["on"] - edge))
        edge = max(edge, x["off"])
    empty.append(max(0., stop - edge))
    times = [begin] + [g[0]["on"] for g in groups.values()] + [stop]
    gaps = [b - a for a, b in zip(times, times[1:])]
    singles = [g[0] if len(g) == 1 else None for g in groups.values()]

    def linked(x, y, limit):
        return (x and y and 0 < abs(x["m"] - y["m"]) <= limit
                and .06 <= y["on"] - x["on"] <= .75
                and y["tick"] - x["tick"] <= 576
                and abs(y["on"] - x["off"]) <= .18)

    def phrases(limit):
        line, out = [], []
        for y in singles + [None]:
            if line and not linked(line[-1], y, limit):
                if len(line) >= 4 and len({x["m"] for x in line}) >= 3:
                    out.append(dict(notes=len(line), first=round(line[0]["on"], 4),
                                    last=round(line[-1]["on"], 4),
                                    keys=[x["m"] for x in line]))
                line = []
            if y:
                line.append(y)
        return out

    # An inner step must have a *third* key above both pitches held through
    # both attacks. Counting all rearticulations below a high note inflates it.
    inner = 0
    for x, y in zip(singles, singles[1:]):
        if linked(x, y, 2) and any(z["m"] > max(x["m"], y["m"]) and
                z["on"] < x["on"] and z["off"] > y["on"] for z in right):
            inner += 1
    strict, connected = phrases(2), phrases(5)
    return dict(seconds=round(stop - begin, 4), attacks=sum(map(len, groups.values())),
                distinctPitches=len({x["m"] for g in groups.values() for x in g}),
                groups=len(groups), singles=sum(bool(x) for x in singles),
                dyads=sum(len(g) == 2 for g in groups.values()),
                blocks=sum(len(g) >= 3 for g in groups.values()),
                singles60ms=sum(len(g) == 1 for g in clusters),
                chords60ms=sum(len(g) >= 2 for g in clusters),
                innerSteps=inner, stepRuns=strict, connected=connected,
                stepNotes=sum(r["notes"] for r in strict),
                longestStepRun=max((r["notes"] for r in strict), default=0),
                longestConnected=max((r["notes"] for r in connected), default=0),
                longestAttackGap=round(max(gaps), 4), noRightKeySeconds=round(sum(empty), 4),
                longestNoRightKey=round(max(empty), 4))


def summarize(take, count):
    rows, bass = take["contacts"], take["bass"]
    window = measure(rows, 0., bass[count])
    events = [dict(midi=m, quarters=q, **measure(rows, bass[i], bass[i+1]))
              for i, (m, _, q, _) in enumerate(take["score"][:count])]
    assert window["attacks"] == sum(x["attacks"] for x in events)
    left = [[x["tick"], x["m"], x["track"]] for x in rows
            if x["hand"] == "L" and x["on"] < bass[count]]
    return dict(window=window, events=events, left=left, **take)


def audit(api, spec, count):
    return summarize(capture(api, spec), count)


def panel_summary(rows):
    totals = []
    for name in ("pedal", "changing"):
        for level in LEVELS:
            group = [r for r in rows if r["name"] == name and r["spec"]["florid"] == level]
            windows = [r["window"] for r in group if "window" in r]
            if not windows:
                continue
            summary = dict(case=name, florid=level, verified=len(windows),
                           retried=sum(r["played"] != r["spec"]["seed"] for r in group if "played" in r),
                           **{k: sum(w[k] for w in windows) for k in
                              ("attacks", "groups", "singles", "dyads", "blocks", "singles60ms",
                               "chords60ms", "innerSteps", "stepNotes")},
                           runs=sum(len(w["stepRuns"]) for w in windows),
                           withRuns=sum(bool(w["stepRuns"]) for w in windows),
                           longestSteps=[w["longestStepRun"] for w in windows],
                           longestConnected=[w["longestConnected"] for w in windows],
                           medianMaxGap=round(statistics.median(w["longestAttackGap"] for w in windows), 3),
                           medianNoKey=round(statistics.median(w["noRightKeySeconds"] for w in windows), 3))
            totals.append(summary)
            print(json.dumps(summary), flush=True)
    return totals


def save(label, meta, rows):
    out = LOCAL / f"passage_{label}.json"
    payload = dict(**meta, seeds=SEEDS, definition=measure.__doc__,
                   summary=panel_summary(rows), runs=rows)
    out.write_text(json.dumps(payload, indent=1) + "\n")
    print(out, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla", type=int, choices=(115, 117))
    parser.add_argument("--passaggi", action="store_true",
                        help="Apply the experimental long-figure policy to --vanilla 117 only")
    parser.add_argument("--label", required=True)
    parser.add_argument("--against", help="Check fixed requests, played seeds and LH attacks against a prior panel label")
    args = parser.parse_args()
    if args.passaggi and args.vanilla != 117:
        parser.error("--passaggi requires --vanilla 117")
    if not all(re.fullmatch(r"[A-Za-z0-9_-]+", s) for s in (args.label, args.against or "none")):
        parser.error("label must be a file stem")
    if args.against == args.label:
        parser.error("pick a distinct output label")
    prior = None
    if args.against:
        prior = json.loads((LOCAL / f"passage_{args.against}.json").read_text())["runs"]
        assert len(prior) == len(cases()) * len(LEVELS) * len(SEEDS)
    specs = cases()
    api, meta = load(args.vanilla, use_passaggi=args.passaggi)
    print(json.dumps(meta), flush=True)
    rows = []
    for name, (template, count) in specs.items():
        for level in LEVELS:
            for seed in SEEDS:
                spec = dict(template, florid=level, seed=seed)
                row = dict(name=name, spec=spec, count=count)
                try:
                    row.update(audit(api, spec, count))
                    if prior:
                        ref = prior[len(rows)]
                        assert ref["name"] == name and ref["spec"] == spec and count == ref["count"]
                        assert ref["played"] == row["played"], "played seed changed"
                        assert ref["left"] == row["left"], "left hand attacks changed"
                        row["changedMIDI"] = ref["sha256"] != row["sha256"]
                except (AssertionError, ValueError) as exc:
                    row["error"] = repr(exc)
                    print(name, level, seed, row["error"], flush=True)
                rows.append(row)
    save(args.label, meta, rows)
    if any("error" in r for r in rows):
        raise SystemExit("Failed verification, see panel errors")


if __name__ == "__main__":
    main()
