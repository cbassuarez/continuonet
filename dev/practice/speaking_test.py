"""Compare issued R120 harpsichord attacks with the grip chosen in each slot.

CONTINUONET_ROUND=120 .venv/bin/python -IB dev/practice/speaking_test.py
CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 .venv/bin/python -IB dev/practice/speaking_test.py

Run in separate processes. Key gaps measure physical release, not sample decay.
"""
import json
from pathlib import Path
import statistics
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import passage_audit as audit
import preview

LEVELS = (0, .25, .5, .75, 1)
WINDOWS = {"pedal": (0, 5), "changing": (3, 4)}  # bass event slices
COUNTS = ("attacks", "interior", "interiorInGrip", "inGrip", "outside", "outsidePC", "repeated",
          "supported", "turns", "outsideRuns", "stepNotes")


def turns(right):
    """Single-key step reversals outside the grip, including neighbour returns.

    Match the timing and step limits of passage_audit. A simultaneous attack
    or a long gap breaks the line. Consecutive turns can overlap.
    """
    groups = {}
    for x in right:
        groups.setdefault(x["tick"], []).append(x)
    line, out = [], []
    for g in groups.values():
        if len(g) != 1:
            line = []
            continue
        y = g[0]
        if line:
            x = line[-1]
            if not (0 < abs(y["m"] - x["m"]) <= 2 and .06 <= y["on"] - x["on"] <= .75
                    and y["tick"] - x["tick"] <= 576 and abs(y["on"] - x["off"]) <= .18):
                line = []
        line.append(y)
        if len(line) >= 3:
            a, b, c = line[-3:]
            if (b["m"] - a["m"]) * (c["m"] - b["m"]) < 0 and any(
                    not z["inGrip"] for z in (a, b, c)):
                out.append(b["tick"])
    return out


def inspect(api, name, spec):
    import record
    reader = api["reader"]
    native, plans = reader.chains, []

    def observe(**kw):
        p = native(**kw)
        plans.append(p)
        return p

    with patch.object(reader, "chains", observe):
        take = audit.capture(api, spec)  # verifies MIDI, bass, figures and fingers
    p = plans[-1]  # capture checked this plan against the actual returned MIDI
    a, b = WINDOWS[name]
    events = take["score"][a:b]
    assert [(m, q, d) for m, q, d, _ in events] == (
        [(50, i * 4, 4) for i in range(5)] if name == "pedal" else [(53, 8, 8)])
    start, stop = take["bass"][a], take["bass"][b]
    at = record.clock(p)[1]
    rows = take.pop("contacts")
    fingers = {(f["tick"], f["pitch"], f["hand"]): f for f in p["fingering"]["assignments"]}
    for x, action in zip(rows, p["actions"], strict=True):
        f = fingers[x["tick"], x["m"], x["hand"]]
        assert 1 <= f["finger"] <= 5
        x.update(finger=f["finger"], sourceSlot=action["i"])
        if "transfer" in f:
            x["transfer"] = f["transfer"]
    rows.sort(key=lambda x: (x["tick"], x["m"]))
    left = [x for x in rows if x["hand"] == "L"]
    upper = [x for x in rows if x["hand"] == "R" and x["off"] > start and x["on"] < stop]
    right = [x for x in upper if x["on"] >= start]
    slots = []
    for i, s in enumerate(p["structure"]):
        if not a <= s["event"] < b:
            continue
        lo, hi = round(s["t"] * 960), round((s["t"] + s["d"]) * 960)
        grip = s["voicing"]
        carry = [x for x in upper if x["tick"] < lo < x["end"]]
        fresh = [x for x in right if lo <= x["tick"] < hi]
        # Allow 180 ms for an initial roll. Count a re-strike only when this
        # key already spoke in the slot (including ties). A trip outside the
        # grip resets that evidence. "supported" requires a second key of
        # the grip held throughout that finger's lift and the next attack.
        seen = {x["m"]: x for x in carry}
        for x in fresh:
            m = x["m"]
            x.update(slot=i, inGrip=m in grip, outsidePC=m % 12 not in s["pcs"],
                     interior=x["on"] - at(lo / 960) >= .18)
            if m not in grip:
                seen.clear()
                continue
            if m in seen and x["interior"]:
                prev = seen[m]
                assert prev["end"] <= x["tick"]
                x["lifted"] = round(x["on"] - prev["off"], 5)
                x["supported"] = any(y["m"] != m and y["m"] in grip
                                     and y["tick"] <= prev["end"] and y["end"] > x["tick"]
                                     for y in upper)
            seen[m] = x
        slots.append(dict(i=i, event=s["event"], figure=s["text"], grip=list(grip),
                          pcs=list(s["pcs"]), tick=lo, end=hi, on=at(lo / 960),
                          off=at(hi / 960), carry=[x["m"] for x in carry],
                          fresh=len(fresh), outside=sum(not x["inGrip"] for x in fresh),
                          repeated=sum("lifted" in x for x in fresh)))
    assert slots[0]["on"] == start and slots[-1]["off"] == stop
    assert all(x["end"] == y["tick"] for x, y in zip(slots, slots[1:]))
    w = audit.measure(rows, start, stop)
    assert w["attacks"] == len(right) == sum(s["fresh"] for s in slots)
    for run in w["stepRuns"]:
        run["outside"] = sum(not x["inGrip"] for x in right
                             if run["first"] <= round(x["on"], 4) <= run["last"])
    t = turns(right)
    w.update(interior=sum(x["interior"] for x in right),
             interiorInGrip=sum(x["interior"] and x["inGrip"] for x in right),
             inGrip=sum(x["inGrip"] for x in right),
             outside=sum(not x["inGrip"] for x in right),
             outsidePC=sum(x["outsidePC"] for x in right),
             repeated=sum("lifted" in x for x in right),
             supported=sum(x.get("supported", False) for x in right),
             turns=len(t), turnTicks=t, outsideRuns=sum(r["outside"] > 0 for r in w["stepRuns"]),
             finalRelease=round(max(0., stop - max((x["off"] for x in upper), default=start)), 4))
    return dict(name=name, spec=spec, slots=slots, window=w, upper=upper, left=left, **take)


def compare(row, base):
    assert row["spec"] == base["spec"] and row["name"] == base["name"]
    assert row["score"] == base["score"]

    def lh(r, focus=False):
        return [(x["tick"], x["m"], x["track"]) for x in r["left"]
                if not focus or r["slots"][0]["tick"] <= x["tick"] < r["slots"][-1]["end"]]

    def grips(r):
        return [(s["tick"], s["end"], s["figure"], s["grip"]) for s in r["slots"]]

    return dict(sameMIDI=row["sha256"] == base["sha256"], sameSeed=row["played"] == base["played"],
                sameGrips=grips(row) == grips(base), sameLHAttacks=lh(row) == lh(base),
                sameWindowLH=lh(row, True) == lh(base, True),
                sameLHDetails=row["left"] == base["left"],
                delta={k: row["window"][k] - base["window"][k] for k in COUNTS})


def main():
    if preview.ROUND != "120":
        raise SystemExit("Set CONTINUONET_ROUND=120")
    label = "trial" if preview.SPEAK else "base"
    path = audit.LOCAL / f"speaking-{label}.json"
    cases = audit.cases()
    api, meta = audit.load(None)
    base = None
    if preview.SPEAK:
        base = json.loads((audit.LOCAL / "speaking-base.json").read_text())
        assert base["checkpoint"] == meta["checkpoint"] and base["label"] == "base"
        meta["baseSession"] = base["session"]
    rows, summary = [], []
    for name, (spec, _) in cases.items():
        for amount in LEVELS:
            group = []
            for seed in audit.SEEDS[:3]:
                row = inspect(api, name, dict(spec, seed=seed, florid=amount))
                if base:
                    row["paired"] = compare(row, base["rows"][len(rows)])
                rows.append(row)
                group.append(row)
            totals = {k: sum(r["window"][k] for r in group) for k in COUNTS}
            totals.update(name=name, florid=amount, n=len(group),
                          retries=sum(r["spec"]["seed"] != r["played"] for r in group),
                          noSupported=[r["spec"]["seed"] for r in group if not r["window"]["supported"]],
                          maxRest=max(r["window"]["longestNoRightKey"] for r in group),
                          maxAttackGap=max(r["window"]["longestAttackGap"] for r in group),
                          medianMaxAttackGap=statistics.median(r["window"]["longestAttackGap"] for r in group))
            if base:
                for k in ("sameMIDI", "sameSeed", "sameGrips", "sameWindowLH", "sameLHAttacks", "sameLHDetails"):
                    totals[k] = sum(r["paired"][k] for r in group)
            print(json.dumps(totals), flush=True)
            summary.append(totals)
    path.write_text(json.dumps(dict(label=label, rows=rows, summary=summary, **meta)) + "\n")
    print(path, meta)
    if base:
        assert all(r["paired"]["sameMIDI"] for r in rows if not r["spec"]["florid"])
        # Full written bass already checked by audit.capture. A final octave
        # doubling outside the window can land a few ticks earlier or later.
        assert all(r["paired"]["sameWindowLH"] for r in rows)
        # On the reference seed verify a return within each positive window.
        # A changed take by itself could reflect edits elsewhere in the piece.
        for r in rows:
            if r["spec"]["florid"] and r["spec"]["seed"] == 71111:
                assert r["paired"]["delta"]["supported"] > 0, (r["name"], r["spec"]["florid"])


if __name__ == "__main__":
    main()
