"""Current D and E pedals, paired with an unflagged R120 in a fresh process.

CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 .venv/bin/python -IB dev/practice/preset_speaking.py

The character seed stays at the catalogue's 71102. Vary playback seed and
florid only. Ring estimates end at the earlier of sample lifetime and release,
excluding the bass and room. A held key can already be below that threshold.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import passage_audit as audit
from speaking_controls import ring
from speaking_test import preview, turns

SEEDS = (71111, 73243, 84191, 90733)
LEVELS = (.25, .5, .75, 1)
# Exclusive stop is the next bass onset. D ends halfway into Leonarda's bar 7.
PIECES = {
    "Leonarda": ("Isabella Leonarda, Sonata duodecima", 50, 26,
                 {"pedal": (0, 7), "opening": (0, 2), "written": (2, 5), "return": (5, 7)}),
    "Strozzi": ("Barbara Strozzi, Lagrime mie", 52, 10, {"pedal": (0, 3)}),
}


def window(upper, a, b):
    """Count onsets against contemporaneous grips, including octave displacements.

    A step run is the same linked series of at least four attacks used in the
    passage audit. Count only runs containing an excursion as outside runs.
    Classify gaps via active keys to distinguish spent samples from rests.
    """
    fresh = [x for x in upper if a <= x["on"] < b]
    w = audit.measure(upper, a, b)
    assert w["attacks"] == len(fresh)
    runs = [r for r in w["stepRuns"] if any(not x["inGrip"] and
            r["first"] <= round(x["on"], 4) <= r["last"] for x in fresh)]
    points = sorted({a, b} | {x[k] for x in upper for k in ("on", "off", "life") if a < x[k] < b})
    gaps = []
    alone = 0.
    for t, u in zip(points, points[1:]):
        held = [x for x in upper if x["on"] <= t < x["off"]]
        sounding = sum(t < x["life"] for x in held)
        if sounding == 1:
            alone += u - t
        if sounding:
            continue
        if not gaps or gaps[-1]["end"] != t:
            gaps.append(dict(start=t, end=u, spent=0.))
        gaps[-1]["end"] = u
        if held:
            gaps[-1]["spent"] += u - t
    life = ring(upper, a, b)
    assert life["below"] == round(sum(g["end"] - g["start"] for g in gaps), 4)
    return dict(seconds=w["seconds"], attacks=len(fresh),
                outside=sum(not x["inGrip"] for x in fresh),
                outsidePC=sum(x["outsidePC"] for x in fresh), outsideRuns=len(runs), runs=runs,
                turns=len(turns(fresh)), stepNotes=w["stepNotes"],
                longestWait=w["longestAttackGap"], noKey=w["noRightKeySeconds"],
                ring=life, spent=round(sum(g["spent"] for g in gaps), 4),
                oneKey=round(alone, 4), gaps=gaps)


def observe(api, name, spec):
    from r117 import renew117
    reader = api["reader"]
    native, plans = reader.chains, []

    def read(**kw):
        p = native(**kw)
        plans.append((p, kw.get("light", [])))
        return p

    with patch.object(reader, "chains", read):
        take = audit.capture(api, spec)  # final MIDI, substitutions, score and figure checks
    p, light = plans[-1]
    _, pitch, length, spans = PIECES[name]
    n = spans["pedal"][1]
    assert all(m == pitch for m, *_ in take["score"][:n])
    assert take["score"][n][0] != pitch and take["score"][n][1] == length
    life = renew117.levels()
    keys = sorted((x for x in take["contacts"] if x["on"] < take["bass"][n]),
                  key=lambda x: (x["tick"], x["m"]))
    left = [[x["m"], x["tick"], x["track"]] for x in keys if x["hand"] == "L"]
    upper = [x for x in keys if x["hand"] == "R"]
    slots = []
    for i, s in enumerate(p["structure"]):
        if s["event"] >= n:
            break
        a, b = round(s["t"] * 960), round((s["t"] + s["d"]) * 960)
        fresh = [x for x in upper if a <= x["tick"] < b]
        grip = list(s["voicing"])
        for x in fresh:
            x.update(slot=i, inGrip=x["m"] in grip, outsidePC=x["m"] % 12 not in s["pcs"],
                     life=min(x["off"], x["on"] + life[x["m"]] * .001))
        slots.append(dict(event=s["event"], tick=a, end=b, grip=grip, figure=s["text"],
                          light=i in light, attacks=[x["m"] for x in fresh]))
    assert sum(len(s["attacks"]) for s in slots) == len(upper)
    if name == "Leonarda":
        assert [s["figure"] for s in slots if 2 <= s["event"] < 5] == [
            "9#75", "53", "64", "53", "9#75", "53"]
    bass = take["bass"][:n + 1]
    windows = {label: window(upper, bass[a], bass[b]) for label, (a, b) in spans.items()}
    events = [window(upper, a, b) for a, b in zip(bass, bass[1:])]
    return dict(played=take["played"], verified=take["verified"], transfers=take["transfers"],
                midi=take["sha256"], bass=bass, left=left, slots=slots, upper=upper,
                windows=windows, events=events)


def panel():
    scores = json.loads(subprocess.check_output(["node", HERE / "catalog_test.mjs", "--scores"],
                                               cwd=audit.ROOT))
    api, info = audit.load(None)
    rows = []
    for name, (title, *_) in PIECES.items():
        score = scores[title]
        assert score["seed"] == 71102 and score["style"] == "air" and not score["light"]
        for seed in SEEDS:
            for level in LEVELS:
                spec = dict(score, instrument="harpsichord", seed=seed, florid=level)
                rows.append(dict(name=name, spec=spec, result=observe(api, name, spec)))
    return dict(**info, rows=rows)


def compare(a, b):
    assert a["name"] == b["name"] and a["spec"] == b["spec"]
    x, y = a["result"], b["result"]
    def grips(r):
        return [(s["tick"], s["end"], s["figure"], s["grip"]) for s in r["slots"]]
    return dict(name=a["name"], spec=a["spec"], base=x, trial=y,
                sameSeed=x["played"] == y["played"] == a["spec"]["seed"],
                sameGrips=grips(x) == grips(y), sameLH=x["left"] == y["left"])


def responses(rows, side):
    # The closing bars can still vary when every opening attack is identical.
    # Separate attacks from releases and full-performance MIDI identity.
    takes = [r[side] for r in rows]
    def distinct(*fields):
        return len({tuple(tuple(x[k] for k in fields) for x in t["upper"]) for t in takes})
    return dict(keySequences=distinct("m"), attackSequences=distinct("m", "on"),
                withReleases=distinct("m", "on", "off"),
                lightSlots=[sum(s["light"] for s in t["slots"]) for t in takes],
                perEvent=[[w["attacks"] for w in t["events"]] for t in takes])


def summary(rows, side, label):
    group = [r[side]["windows"][label] for r in rows]
    return dict(attacks=sum(w["attacks"] for w in group),
                outside=sum(w["outside"] for w in group),
                runs=sum(w["outsideRuns"] for w in group),
                turns=sum(w["turns"] for w in group),
                below=round(sum(w["ring"]["below"] for w in group), 3),
                spent=round(sum(w["spent"] for w in group), 3),
                maxGap=max(w["ring"]["longest"] for w in group))


def main():
    assert __debug__ and preview.ROUND == "120"
    if not preview.SPEAK:
        print(json.dumps(panel()))
        return
    base = json.loads(subprocess.check_output(
        [sys.executable, "-IB", Path(__file__).resolve()],
        env={**os.environ, "CONTINUONET_SPEAK": "0"}))
    trial = panel()
    assert base["checkpoint"] == trial["checkpoint"] and base["session"] != trial["session"]
    rows = [compare(a, b) for a, b in zip(base["rows"], trial["rows"], strict=True)]
    totals, response = [], []
    for name, (_, _, _, spans) in PIECES.items():
        for seed in SEEDS:
            group = [r for r in rows if r["name"] == name and r["spec"]["seed"] == seed]
            assert tuple(r["spec"]["florid"] for r in group) == LEVELS
            response.append(dict(name=name, seed=seed, levels=LEVELS,
                                 base=responses(group, "base"), trial=responses(group, "trial")))
            print(name, seed, "distinct trial pitch and onset sequences",
                  response[-1]["trial"]["attackSequences"], "of", len(group))
        for label in spans:
            for level in LEVELS:
                group = [r for r in rows if r["name"] == name and r["spec"]["florid"] == level]
                totals.append(dict(name=name, window=label, florid=level, n=len(group),
                                   base=summary(group, "base", label), trial=summary(group, "trial", label)))
                print(json.dumps(totals[-1]))
    report = dict(session=trial["session"], baseSession=base["session"], checkpoint=trial["checkpoint"],
                  summary=totals, response=response, rows=rows)
    path = audit.LOCAL / trial["session"][:12] / "preset-speaking.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report) + "\n")
    print(path)
    print("Changed pairs", {k: sum(not r[k] for r in rows) for k in ("sameLH", "sameSeed", "sameGrips")})


if __name__ == "__main__":
    main()
