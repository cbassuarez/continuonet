"""Audit bowed divisions in the native practice snapshot. See viol_time_panel.md."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from fractions import Fraction
import inspect
import json
from math import exp
import os
from pathlib import Path
from random import Random
from statistics import mean
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from passage_audit import LOCAL, ROOT, load

SEEDS = range(96131, 96147)
PIN = "4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2"


def forms(api):
    context = dict(seed=71102, instrument="viol", modules=api["modules"])
    scores = json.loads(subprocess.check_output(
        ["node", HERE / "form_test.mjs", "--context"], cwd=ROOT, text=True,
        input=json.dumps(context)))
    assert len(scores) == 17
    return scores


def exercises():
    # Original held-out hosts. Compensate later in the phrase for the varying length.
    base = dict(key="C", school="diruta", instrument="viol", timing="micro",
                style="air", closing="italian", florid=1, passes=1, tries=4)
    for q, bpm in ((1, 60), (1, 30), (1.5, 135), (1.5, 90), (1.5, 45),
                   (2, 120), (2, 60), (2, 30), (3, 90), (4, 120), (4, 60), (8, 120), (8, 60)):
        text = f"C3:53*{q:g} A2*2 D3*2 G2:7*2 C3*{10-q:g} | F2*2 G2*2 | C3*4"
        c = dict(base, meter=4, text=text, bpm=bpm)
        yield f"q{q:g}-{bpm}", 0, c
        if (q, bpm) == (4, 60):
            for name, changes in (("off", dict(florid=0)), ("light", dict(light=[0])),
                                  ("solo", dict(hands=[[0, 0, 1, "solo"]])),
                                  ("silent", dict(silent=[0]))):
                yield name, 0, dict(c, **changes)
    for meter in ("3/4", "6/8"):
        for style in (("air", "sicilienne") if meter == "6/8" else ("air",)):
            for beat in (0, .5, 1, 1.5):
                # Host is always event 1. The figure and pitch stay fixed.
                text = (f"G2*{3+beat:g} C3:53*1.5 A2*1.5 D3*1.5 G2*1.5 "
                        f"C3*{3-beat:g} | F2*1.5 G2*1.5 | C3*3")
                yield f"{meter}-{style}-{beat:g}", 1, dict(
                    base, meter=meter, style=style, bpm=60, text=text)


@contextmanager
def observe(strings):
    """Attach passive receipts to the original decisions, including rejected offers."""
    gesture = strings.viol_gesture
    propose, play, quick = strings.ornament, gesture.play, gesture.quick_return
    project = strings.project
    flag = os.environ["CONTINUONET_BOW_RHYTHM"] == "1"
    signature, bow = inspect.signature(propose), inspect.signature(play)
    rows, pending, source = [], [], []

    def capture(*args, **kwargs):
        bound = inspect.signature(project).bind(*args, **kwargs)
        bound.apply_defaults()
        assert bound.arguments.get("bow_rhythm", False) == flag
        result = bound.arguments["result"]
        assert not source
        source.extend(tuple(n) for n in result["notes"])
        return project(*args, **kwargs)

    def proposal(*args, **kwargs):
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        assert bound.arguments.get("bow_rhythm", False) == flag
        rng = bound.arguments["rng"]
        state = rng.getstate()
        result = propose(*args, **kwargs)
        pending.append(dict(called=True, drew=rng.getstate() != state,
                            offer=result.copy() if result else None))
        return result

    def stroke(*args, **kwargs):
        bound = bow.bind(*args, **kwargs)
        bound.apply_defaults()
        a = bound.arguments
        state = (a["state"] or {}).copy()
        # A double stop may be retried without a lift after the initial
        # allocation. A retry is part of this host, even if play calls itself.
        if rows and a["start"] == rows[-1]["start"]:
            record = rows[-1]
            assert record["state_in"] == state and record["lifts"] == [True] and not a["lift"]
        else:
            record = pending.pop() if pending else dict(called=False, drew=False, offer=None)
            record.update(start=a["start"], state_in=state, lifts=[])
            rows.append(record)
        assert not pending
        record["lifts"].append(bool(a["lift"]))
        result = play(*args, **kwargs)
        # quick_return may update this exact hand after play returns.
        record["state_out"] = result[2]
        return result

    def finger(*args, **kwargs):
        # Preserve the pre-attempt geometry. The original routine mutates
        # notes, hand and trace on success, leaving no receipt on failure.
        notes, info, hand, window, pcs = list(inspect.signature(quick).bind(*args, **kwargs).arguments.values())[:5]
        key, on, off, _ = notes[-1]
        leave, back = window
        _, fret = hand["shape"][0]
        offsets = [d for d in (3, 4, -3, -4) if (key + d) % 12 in pcs]
        if len(hand["shape"]) != 1 or info["slur"] or info["division"]:
            reason = "occupied"
        elif fret > 4 or hand["neck"] > gesture.fret_mm("viol", 1) / 1000 + 1e-8:
            reason = "position"
        elif min(leave - on, back - leave, off - back) < .095:
            reason = "window"
        elif not offsets:
            reason = "no-supported-third"
        elif not any(0 <= fret + d <= 4 for d in offsets):
            reason = "fret"
        else:
            reason = "seat-or-reach"
        result = quick(*args, **kwargs)
        if not result:
            rows[-1]["failed_return"] = reason
        return result

    with patch.object(strings, "project", capture), patch.object(strings, "ornament", proposal), \
         patch.object(gesture, "play", stroke), \
         patch.object(gesture, "quick_return", finger):
        yield rows, source
    assert not pending


def perform(api, name, config, focus):
    import figures
    from hands import TUNINGS, reachable, pitches
    from opportunity import pulse
    strings = api["string_player"]
    assert config["instrument"] == "viol" and config["passes"] == 1
    meter = str(config["meter"])
    if "/" not in meter:
        meter += "/4"
    bar = 4 * float(Fraction(meter))
    parts = defaultdict(list)
    for j, slot in enumerate(figures.read(config["text"], config["key"], bar)["slots"]):
        parts[slot.event].append((j, slot))
    with observe(strings) as (calls, source):
        result = json.loads(api["realize"](json.dumps(config)))
    take = dict(name=name, focus=focus, spec=config)
    if "error" in result:
        return dict(take, error=result["error"])
    trace = result["trace"]
    assert trace["instrument"] == "viol"
    assert strings.fingerprint([result["notes"], result["bass"], result["length"]]) == result["sha256"]
    grips = {(g["event"], g["part"]): (g, call) for g, call in zip(trace["grips"], calls, strict=True)}
    assert len(grips) == len(calls)
    bass = result["bass"] + [result["length"]]
    assert len(parts) == len(result["bass"])
    sections = trace.get("sections", [])
    if focus is None:
        assert [s["label"] for s in sections] == config["form"]["order"]
    rows = []
    consumed = 0
    off = {}
    for i, slots in parts.items():
        section = next((s for s in sections if s["first"] <= i < s["stop"]), {})
        span = (bass[i + 1] - bass[i]) / len(slots)
        for k, (j, s) in enumerate(slots):
            start = bass[i] + k * span
            end = start + span
            notes = [(m, on, stop, tag) for m, on, stop, tag in result["notes"]
                     if start - 1e-8 <= on < end - 1e-8]
            consumed += len(notes)
            solo = any(a == i and lo <= k / len(slots) < hi for a, lo, hi, _ in config.get("hands", []))
            mask = [key for key, condition in (
                ("silent", i in config.get("silent", [])), ("light", j in config.get("light", [])),
                ("solo", solo), ("off", not config["florid"]), ("multipart", len(slots) != 1),
                ("terminal", i + 1 == len(parts))) if condition]
            row = dict(event=i, part=k, beat=s.beat, phase=round(s.beat % pulse(meter) / pulse(meter), 5),
                       quarter=s.d, span=span, mask=mask, crosses=s.beat + s.d > bar + 1e-6,
                       section=section.get("label"), previous=section.get("previous"), notes=len(notes),
                       wire=notes)
            rows.append(row)
            if "silent" in mask:
                assert not notes and (i, k) not in grips
                row.update(status="masked", called=False, offer=None, drew=False, division=None,
                           reversals=0, reattacks=0, new_pitch=0)
                continue
            g, call = grips.pop((i, k))
            assert g["at"] == call["start"] and abs(g["at"] - start) < 1e-8 and g["written"] == s.b and notes
            assert reachable("viol", g["shape"]) and pitches("viol", g["shape"]) == g["pitches"]
            assert all(0 <= v <= .60 for stroke in g["strokes"] for v in stroke["position"])
            for stroke in g["strokes"]:
                a, b = stroke["position"]
                travel = stroke["speed_m_s"] * stroke["direction"] * (stroke["off"] - stroke["on"])
                assert abs(b - a - travel) < 1e-8
            for m, on, stop, tag in notes:
                course = (tag >> 1) & 7
                assert 1 <= course <= 6
                fret = m - TUNINGS["viol"][course - 1]
                assert 0 <= fret <= 7 and bool(tag & 128) == (fret == 0)
                assert off.get(course, 0) <= on < stop <= end + 1e-8
                off[course] = stop
            div = g["division"]
            offer = call["offer"]
            assert not mask or not (offer or div)
            assert not div or offer
            if mask:
                status = "masked"
            elif div:
                status = "issued"
            elif offer:
                status = call.get("failed_return", "lift" if offer["kind"] == "rejoin" else "declined")
            elif not call["called"]:
                status = "skipped"
            elif not call["drew"]:
                status = "short-written" if s.d < 1.5 else "short-clock" if span < .72 else "no-draw"
            else:
                status = "no-offer"
            width = len(g["shape"])
            turns = len(g["strokes"]) - 1
            counts = Counter(m for m, *_ in notes)
            assert set(g["pitches"]) <= set(counts)
            extra = len(notes) - (turns + 1) * width
            new = sum(n for pitch, n in counts.items() if pitch not in g["pitches"])
            assert bool(div) == (extra > 0) and extra >= new
            assert len(call["lifts"]) == 1 or (not div and call["lifts"] == [True, False])
            if div:
                assert extra == (2 if div["kind"] == "return" else 1)
                # Only the last quarter may divide. A long host can cross
                # the barline but the final pair itself must fit one bar.
                assert round(s.beat + s.d - 1, 8) % bar + 1 <= bar + 1e-6
                unit = span / s.d
                leave, back = end - unit, end - unit * (1 - div["split"])
                if div["kind"] == "return":
                    a, b, c = notes[-3:]
                    assert width == new == 1 and a[0] == c[0] == g["pitches"][0]
                    assert b[0] == div["pitch"] and abs(b[0]-a[0]) in (3, 4)
                    assert all(((n[3] >> 1) & 7) == g["shape"][0][0] for n in (a, b, c))
                    assert 0 <= b[0] - TUNINGS["viol"][g["shape"][0][0]-1] <= 4
                    assert abs(a[2] + div["seat_s"][0] - leave) < 1e-8
                    assert abs(b[1] - leave) < 1e-8 and abs(c[1] - back) < 1e-8
                    assert abs(b[2] + div["seat_s"][1] - back) < 1e-8
                    assert b[0] % 12 in s.pcs
                    # Probe support against the actual new note, excluding
                    # silence for reseating the original finger.
                    overlap = max((min(b[2], stop) - max(b[1], on)
                                   for m, on, stop, _ in source if m % 12 == b[0] % 12), default=0.)
                    row.update(overlap_s=max(0., overlap))
                else:
                    assert width == 2 and not new and div["kind"] == "rejoin"
                    upper = [n for n in notes if n[0] == g["pitches"][1]]
                    assert abs(upper[-2][2] - leave) < 1e-8 and abs(upper[-1][1] - back) < 1e-8
            row.update(**call, status=status, width=width, division=div, reversals=turns,
                       reattacks=extra - new, new_pitch=new, echo=g.get("echo", False), shape=g["shape"])
    assert not grips and consumed == len(result["notes"])
    return dict(take, played=result["seed"], rows=rows, sha=result["sha256"], proposal=trace["proposalSHA256"])


def classify(report):
    """Reconstruct the first baseline draw. Do not infer a trial's hidden policy."""
    sys.path.insert(0, str(ROOT / "pretrain/instrument_practice"))
    from opportunity import features
    def bank(name):
        return json.loads((ROOT / f"pretrain/instrument_practice/{name}.json").read_text())
    w = bank("time")["pretrain"]["written"]
    slope = bank("divisions")["renewed"]["weights"]["clock"][-1]
    for take in report["takes"]:
        c = take["spec"]
        for row in take.get("rows", []):
            if report["trial"] or not row["drew"]:
                continue
            x = features(row["quarter"], row["span"], row["beat"], c["meter"])
            offset = slope * (x[-1] - features(1, 1, 0, 4)[-1])
            z = sum(a*b for a, b in zip(w, x, strict=True)) + offset
            chance = c["florid"] * (.25 if c["style"] == "sicilienne" else 1) / (1 + exp(-z))
            draw = Random(take["played"] + 8191 * (row["event"] + 1)).random()
            row.update(baseline_probability=chance, first_draw=draw)
            assert bool(row["offer"]) == (draw < chance and not row["crosses"])
            if row["offer"]:
                assert abs(row["offer"]["offer"] - chance) < 1e-10
            if draw < chance and row["crosses"]:
                row["status"] = "barline"


def counts(rows):
    return dict(n=len(rows), seconds=round(mean(r["span"] for r in rows), 4) if rows else None,
                draws=sum(r["drew"] for r in rows), offers=sum(bool(r["offer"]) for r in rows),
                issued=sum(bool(r["division"]) for r in rows), new=sum(r["new_pitch"] for r in rows),
                replay=sum(r["reattacks"] for r in rows),
                rejoins=sum((r["division"] or {}).get("kind") == "rejoin" for r in rows),
                bow_only=sum(r["reversals"] * r.get("width", 0) for r in rows),
                retries=sum(len(r.get("lifts", [])) > 1 for r in rows),
                unsupported=sum(r.get("overlap_s") == 0 for r in rows),
                status=dict(Counter(r["status"] for r in rows)))


def summarize(report):
    exercise = defaultdict(list)
    forms = {}
    errors = []
    retries = []
    for t in report["takes"]:
        name, target = t["name"], t["focus"]
        if "error" in t:
            errors.append((name, t["spec"]["seed"], t["error"]))
            continue
        if t["played"] != t["spec"]["seed"]:
            retries.append((name, t["spec"]["seed"], t["played"]))
        if target is None:
            forms[name] = t["rows"]
        else:
            r = t["rows"][target]
            assert r["event"] == target and r["part"] == 0
            exercise[name].append(r)
    allforms = [r for rows in forms.values() for r in rows]
    summary = dict(exercises={name: counts(rows) for name, rows in exercise.items()},
                   forms={name: counts(rows) for name, rows in forms.items()},
                   allforms=counts(allforms), errors=errors, retries=retries)
    for label, group in (("duration", lambda r: r["quarter"]),
                         ("phase", lambda r: r["phase"]),
                         ("repeat", lambda r: bool(r["previous"]))):
        grouped = defaultdict(list)
        for row in allforms:
            grouped[str(group(row))].append(row)
        summary[label] = {k: counts(rows) for k, rows in sorted(grouped.items())}
    return summary


def difference(a, b):
    """Compare one played slot. Keep hand carry separate from the audible stream."""
    assert all(a[key] == b[key] for key in ("event", "part", "beat", "span", "quarter", "mask", "section"))
    def kind(row, key):
        return (row[key] or {}).get("kind")

    def state_diff(key):
        x, y = a.get(key, {}), b.get(key, {})
        return sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k))

    before, after = state_diff("state_in"), state_diff("state_out")
    old, new = kind(a, "division"), kind(b, "division")
    x, y = a["wire"], b["wire"]
    flags = []
    if x != y:
        flags.append("wire")
        if [n[0] for n in x] != [n[0] for n in y]:
            flags.append("pitches_or_count")
        elif [n[:3] for n in x] == [n[:3] for n in y]:
            flags.append("tags_only")
        elif [n[1] for n in x] == [n[1] for n in y] and [n[3] for n in x] == [n[3] for n in y]:
            flags.append("releases_only")
        if old != new:
            flags.append("added" if not old else "removed" if not new else "replaced")
        elif before:
            flags.append("changed_with_carry")
        else:
            flags.append("changed_same_hand")
        if a["status"] == "barline" and new:
            flags.append("opened_" + new)
        elif a.get("overlap_s") == 0 and not new:
            flags.append("unsupported_removed")
        else:
            flags.append("other_wire")
        if before:
            flags.append("wire_with_carry")
    if before:
        flags.append("incoming")
    if after:
        flags.append("outgoing")
    if b.get("overlap_s") == 0:
        flags.append("unsupported")
    if kind(a, "offer") != kind(b, "offer"):
        flags.append("offer")
    if len(b.get("lifts", ())) > 1:
        flags.append("retry")
    for key in ("shape", "echo", "reversals"):
        if a.get(key) != b.get(key):
            flags.append(key)
    return dict(event=a["event"], part=a["part"], before=before, after=after, flags=flags,
                status=[a["status"], b["status"]], division=[old, new])


def compare():
    def read(label, flag):
        report = json.loads((LOCAL / f"viol_time_{label}.json").read_text())
        assert report["trial"] == flag and report["checkpoint"] == PIN
        assert not report["summary"]["errors"] and not report["summary"]["retries"]
        return report

    left, right = read("baseline", False), read("trial", True)
    changes = []
    stats = defaultdict(Counter)
    for a, b in zip(left["takes"], right["takes"], strict=True):
        assert all(a[k] == b[k] for k in ("spec", "focus", "name", "proposal", "played"))
        target = a["focus"]
        group = "forms" if target is None else "exercises"
        stats[group]["takes"] += 1
        slots = []
        changed = False
        for i, (x, y) in enumerate(zip(a["rows"], b["rows"], strict=True)):
            diff = difference(x, y)
            tags = diff["flags"]
            categories = [group]
            if target is not None:
                categories.append("targets" if i == target else "other")
            for category in categories:
                stats[category]["slots"] += 1
                stats[category].update(tags)
            changed |= "wire" in tags
            if tags:
                slots.append(diff)
        assert changed == (a["sha"] != b["sha"])
        stats[group]["changed_takes"] += changed
        if slots:
            changes.append(dict(name=a["name"], seed=a["played"], changed=changed, slots=slots))
    out = dict(sessions=[left["session"], right["session"]], checkpoint=PIN, summary=stats, changes=changes)
    path = LOCAL / "viol_time_pairs.json"
    path.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(json.dumps(stats, indent=2))
    print(path)
    # These are scope checks for this specific intervention, independent of
    # any expected acceptance rate. A future policy needs its own review.
    for group in ("exercises", "forms"):
        assert not any(stats[group][k] for k in ("unsupported", "other_wire", "shape", "echo", "reversals"))
    assert stats["targets"]["added"] > 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--instrument", choices=("viol",), default="viol")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summary-only", action="store_true", help="Recompute summaries from the existing run")
    mode.add_argument("--compare", action="store_true", help="Pair the two saved runs by seed, score and proposal")
    args = parser.parse_args()
    assert __debug__ and os.environ["CONTINUONET_ROUND"] == "120" and os.environ["CONTINUONET_SPEAK"] == "2"
    if args.compare:
        return compare()
    assert os.getenv("CONTINUONET_BOW_RHYTHM") in ("0", "1")
    flag = os.getenv("CONTINUONET_BOW_RHYTHM") == "1"
    path = LOCAL / ("viol_time_trial.json" if flag else "viol_time_baseline.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    if args.summary_only:
        report = json.loads(path.read_text())
    else:
        report = run(args.instrument, flag)
    assert report["trial"] == flag and report["checkpoint"] == PIN
    classify(report)
    report["summary"] = summarize(report)
    print(report["summary"]["allforms"])
    print("Errors", report["summary"]["errors"], "retries", report["summary"]["retries"])
    path.write_text(json.dumps(report, separators=(",", ":")) + "\n")
    print(path)
    if report["summary"]["errors"]:
        raise SystemExit(1)


def run(instrument, flag):
    api, meta = load(None)
    assert meta["checkpoint"] == PIN
    catalog = forms(api)
    takes = []
    for name, focus, c in exercises():
        for seed in SEEDS:
            takes.append(perform(api, name, dict(c, seed=seed), focus))
        print(name, Counter(t["rows"][focus]["status"] if "rows" in t else "error"
                            for t in takes[-len(SEEDS):]), flush=True)
    for name, c in catalog.items():
        t = perform(api, name, c, None)
        takes.append(t)
        print(name, Counter(r["status"] for r in t.get("rows", [])), t.get("error", ""), flush=True)
    return dict(**meta, trial=flag, instrument=instrument, takes=takes)


if __name__ == "__main__":
    main()
