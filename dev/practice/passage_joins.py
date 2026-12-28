"""Four fixed-seed returns through the live practice bridge, without a browser.

CONTINUONET_ROUND=115 CONTINUONET_PASSAGGI=1 .venv/bin/python -IB dev/practice/passage_joins.py
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, load, request

WRITTEN = "13ce74ac571531c99fd8769984d750c78704167744a71449e178f67f3cced3c4"
SCORE = "057ae81da9d9a1ac9da200a1f0f84426640bf0f4e253aba8a9e76a4b9f2287e8"


def issue(api, c):
    result = json.loads(api["realize"](json.dumps(c)))
    assert "error" not in result, result
    assert result["seed"] == c["seed"], (result["seed"], c["seed"])
    assert all(0 <= on < off <= result["length"] + 1e-8 for _, on, off, _ in result["notes"])
    return result


def schedule(physical):
    """Recover sounding key intervals from the committed tempo and finger rows."""
    import keyaudit
    clock = keyaudit.clock(physical["tempo"])
    return sorted((r["pitch"], clock(r["tick"]) / 960e6, clock(r["end"]) / 960e6)
                  for r in physical["rows"])


def matches(physical, notes):
    for a, b in zip(schedule(physical), sorted(notes), strict=True):
        assert all(abs(x - y) < 1e-7 for x, y in zip(a, b, strict=True)), (a, b)


def stream(api, base, report):
    import assess10, figcheck, figures, keyaudit, record, substitution15
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r029.contact import contact29
    from r106 import form106

    source = figures.read(base["text"], base["key"], 4)["events"]
    n = len(source)
    assert sha256(base["text"].encode()).hexdigest() == WRITTEN
    assert api["_terminal_identity"](base, base["text"].replace("|", " ").split()) == SCORE
    after = whole = None
    history, issued = [], []
    elapsed = 0.
    read = api["reader"].chains
    plans = []

    def observe(**kw):
        p = read(**kw)
        plans.append((kw["text"], p))
        return p

    for j in range(4):
        last = j == 3
        keep = None if last else n
        c = dict(base, continuation=dict(keep=keep, after=after))
        if not last:
            c["finish"] = "D3*4 | D3*4"
        plans.clear()
        with patch.object(api["reader"], "chains", observe):
            r = issue(api, c)
        text, p = plans[-1]
        join = r["join29"]
        midi = assess10.encode(p)
        assert sha256(midi).hexdigest() == r["sha256"] == join["source"] == p["round024"]["sha256"]
        raw = keyaudit.decode(midi)
        assert keyaudit.scan(*raw)["passed"] and substitution15.verify(*raw, p["fingering"]["assignments"])
        assert p["bass"][:n] == source and len(p["bass"]) == n + (0 if last else 2)
        at = record.clock(p)[1]
        assert r["bass"] == [at(t) for _, t, _, _ in p["bass"]]
        for a, (m, on, off, _) in zip(p["actions"], r["notes"], strict=True):
            assert (a["m"], at(round(a["on"]*960)/960), at(round(a["end"]*960)/960)) == (m, on, off)

        assert join["before"] == (after and after["digest"]) and join["keep"] == keep
        assert join["resolved"] == (after["body"]["owed"] if after else [])
        delay = join["pause_ms"]
        assert type(delay) is int and 0 <= delay <= 80 and (j or delay == 0)
        after = join["after"]
        body = after["body"]
        assert fingerprint(body) == after["digest"] and body["closed"] == last and body["stages"] == j+1
        observed, = p["round024"]["variation106"]
        assert (observed["first"], observed["stop"], observed["previous"]) == (0, n, j)
        assert observed["played"] == form106.describe(p, 0, n)
        history.append(observed["played"])
        if not last:
            assert join29.state_of(after)["form106"] == dict(score=SCORE, past=history)

        # Reconstruct the same attack margin and truncation as Performance.add.
        cut = r["length"] if last else r["bass"][n]
        notes = [(m, on, min(off, cut)) for m, on, off, _ in r["notes"] if last or on < cut - .01]
        assert len(notes) == join["notes"]
        # History is pruned. Keep the current committed fingering, including
        # any handoff edits, and independently verify all four parts together.
        start = body["starts"][-1]
        hand = body["physical"]
        part = dict(cut=hand["cut"] - start,
                    rows=[contact29._shift(row, -start) for row in hand["rows"] if row["tick"] >= start],
                    tempo=[(t-start, u) for t, u in hand["tempo"] if t >= start])
        assert contact29._valid(hand) and contact29._valid(part)
        matches(part, notes)
        events = [[x["pitch"], x["tick"]/960, (x["end"]-x["tick"])/960, int(x["track"] == 0)]
                  for x in part["rows"]]
        checks = []
        for line in (base["text"], text):
            checked = figcheck.check(line, p["sig"], events, .01)
            assert checked["bass"]["pitches_and_onsets_match"] and not checked["misses"], checked["misses"]
            checks.append(checked["hits"])
        elapsed += delay / 1000
        issued.extend((m, on+elapsed, off+elapsed) for m, on, off in notes)
        elapsed += cut
        whole = contact29._join(whole, part, delay, part["rows"]) if whole else part
        assert contact29._valid(whole)
        matches(whole, issued)
        assert abs(keyaudit.clock(whole["tempo"])(whole["cut"]) / 960e6 - elapsed) < 1e-7
        row = dict(previous=j, seed=r["seed"], before=join["before"], after=after["digest"],
                   closed=last, pauseMs=delay, edits=join["edits"], midiSHA256=r["sha256"],
                   issuedSHA256=fingerprint(notes), notes=len(notes), discarded=len(r["notes"])-len(notes),
                   literalHits=checks[0], proposedHits=checks[1], attempts=len(plans),
                   played=observed["played"], refusals=join.get("refusals", []))
        report["stream"].append(row)
        print("pass", j+1, len(notes), "issued,", delay, "ms pause", row["issuedSHA256"][:12], flush=True)
    report.update(verified=len(issued), length=elapsed, wholeSHA256=fingerprint(issued),
                  distinctPasses=len({r["issuedSHA256"] for r in report["stream"]}))


def control(api, base, tag, options):
    from r024.ledger24 import fingerprint
    c = dict(base, **options)
    live = issue(api, c)
    saved = api["_passage_read"]
    try:
        api["_passage_read"] = api["pedal_improv"].read
        reference = issue(api, c)
    finally:
        api["_passage_read"] = saved
    a, b = live["bass"][1:3]
    sounding = [m for m, on, off, _ in live["notes"] if on < b-.01 and off > a+.01]
    if tag in ("silent", "hands"):
        assert sounding == ([] if tag == "silent" else [50]), sounding
    if tag == "viol":
        assert live["trace"]["instrument"] == "viol" and live["trace"]["grips"]
    return dict(options=options, same=live == reference, notes=len(live["notes"]),
                trial=live["sha256"], reference=reference["sha256"],
                schedule=[fingerprint([r["notes"], r["bass"], r["length"]]) for r in (live, reference)])


def main():
    if not __debug__ or os.getenv("CONTINUONET_ROUND") != "115" or os.getenv("CONTINUONET_PASSAGGI") != "1":
        raise SystemExit(__doc__)
    base = dict(request(), seed=71111, closing="key")
    api, info = load(None)
    report = dict(**info, spec=base, writtenSHA256=WRITTEN, score=SCORE, stream=[], controls={}, failures={})
    try:
        stream(api, base, report)
    except Exception:
        report["failures"]["stream"] = traceback.format_exc()
    controls = dict(silent=dict(silent=[1]), hands=dict(hands=[[1, 0, 1, "bare"]]),
                    light=dict(light=[1]), dance=dict(style="allemande", florid=.75),
                    viol=dict(instrument="viol"), zero=dict(florid=0), active={})
    for tag, options in controls.items():
        try:
            row = report["controls"][tag] = control(api, base, tag, options)
            assert row["same"] == (tag != "active")
            assert (row["schedule"][0] == row["schedule"][1]) == row["same"]
            print(tag, "same" if row["same"] else "changed", flush=True)
        except Exception:
            report["failures"][tag] = traceback.format_exc()
    out = LOCAL / "passage_joins.json"
    out.write_text(json.dumps(report, indent=1) + "\n")
    print(out, report["failures"])
    if report["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
