"""Paired R117 checks for long-figure proposals.

Run .venv/bin/python -IB dev/practice/passage_controls.py in a fresh process.
The marked intervals refer to written bass events, with the end excluded.
The amount, notation, seed and native entry point are identical within a pair.
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, capture, load, measure, request


def cases():
    base = request()

    def case(name, text, key, meter, bpm, seed, focus, amount=1, exact=False, **extra):
        spec = dict(base, text=text, key=key, meter=meter, bpm=bpm, seed=seed,
                    florid=amount, **extra)
        return dict(name=name, spec=spec, focus=focus, exact=exact)

    # New exercises. Within the first pair only the meter changes.
    flat = "F3*3 | D3*3 | Bb2:53*6 | C3*3 | F3*3"
    for meter in ("3/4", "6/8"):
        yield case("flat-six-" + meter, flat, "F", meter, 69, 80317, (2, 3))
    yield case("compound-pedal", "C3*3 | " + "G2*3 | " * 6 + "C3*3",
               "C", "6/8", 78, 30703, (1, 7), .75)
    yield case("minor-cut", "G2*4 | C3*8 | D3:#3*4 | G2*4",
               "Gm", "2/2", 54, 42073, (1, 2))
    yield case("triple-sixth", "D3*6 | B2*3 G2*3 | E3:6*12 | A2*6 | D3*6",
               "D", "3/2", 72, 73031, (3, 4), .75)
    yield case("minor-tonic", "A2*4 | " * 7 + "D3*4 | E3:#3*4 | A2*4",
               "Am", "4/4", 52, 82019, (0, 7), .5)
    yield case("written-resolution", "F3*4 | Bb2*4 | C3:4-3*8 | F3*4",
               "F", "4/4", 62, 23057, (2, 3))
    mixed = "C3*1 E3*1 F3*1 D3*1 | G2*16 | C3*1 A2*1 G2*1 C3*1"
    for instrument in ("harpsichord", "organ"):
        yield case("single-dominant-" + instrument, mixed, "C", "4/4", 56,
                   51071, (4, 5), .5, instrument=instrument)

    # Exact controls. The long dominant is the only eligible slot in mixed.
    yield case("light-only-long", mixed, "C", "4/4", 56, 51071, (4, 5),
               .5, True, light=[4])
    yield case("light-all", flat, "F", "6/8", 69, 80317, (2, 3),
               1, True, light=list(range(5)))
    yield case("off", mixed, "C", "4/4", 56, 51071, (4, 5), 0, True)
    yield case("sparse", flat, "F", "3/4", 69, 80317, (2, 3), .25, True)
    yield case("short-quarter", "D3*1 A2*1 B2*1 G2*1 | E3*1 A2*1 A2*1 D3*1",
               "D", "4/4", 72, 61013, (0, 7), .75, True)
    yield case("short-compound", "F3*1.5 D3*1.5 | Bb2*1.5 C3*1.5 | C3*1.5 F3*1.5",
               "F", "6/8", 48, 58061, (0, 5), 1, True)
    yield case("quick-halves", "C3*2 F3*2 | D3*2 E3*2 | A2*2 D3*2 | G2*2 C3*2",
               "C", "4/4", 150, 42029, (0, 7), 1, True)

    # Follow up on the two .5 dominant spans above at full ornamentation.
    for instrument in ("harpsichord", "organ"):
        yield case("florid-dominant-" + instrument, mixed, "C", "4/4", 56,
                   51071, (4, 5), 1, instrument=instrument)


def run(api, spec, focus):
    # Observe failed seeds inside the bridge's own retry loop. Never replace a
    # failed call or select a new seed in this harness.
    reader = api["reader"]
    chains = reader.chains
    attempts = []

    def observe(**kw):
        record = dict(seed=kw["seed"])
        attempts.append(record)
        try:
            return chains(**kw)
        except Exception as exc:
            record["error"] = repr(exc)[:400]
            raise

    row = dict(attempts=attempts)
    try:
        with patch.object(reader, "chains", observe):
            take = capture(api, spec)
        assert attempts[-1]["seed"] == take["played"]
        first, end = focus
        bass, contacts = take["bass"], take["contacts"]
        a, b = bass[first], bass[end]
        window = measure(contacts, a, b)
        counts = [measure(contacts, bass[i], bass[i+1])["attacks"] for i in range(first, end)]
        assert sum(counts) == window["attacks"]
        row.update({k: take[k] for k in ("played", "sha256", "verified", "transfers", "figures")})
        row.update(perBass=counts, left=[[x["tick"], x["m"], x["track"]] for x in contacts
                                         if x["hand"] == "L" and a <= x["on"] < b],
                   **{k: window[k] for k in ("seconds", "attacks", "singles60ms", "chords60ms",
                                             "innerSteps", "stepNotes", "longestStepRun",
                                             "longestConnected", "longestAttackGap")})
    except Exception as exc:
        row["error"] = repr(exc)[:600]
    return row


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    tests = list(cases())
    policy, info = load(117, use_passaggi=True)
    native = dict(policy)
    del native["_audit_policy"]
    for item in tests:
        errors = item["errors"] = []
        for name, api in (("native", native), ("passaggi", policy)):
            row = item[name] = run(api, item["spec"], item["focus"])
            if "error" in row:
                errors.append(name + " failed")
            elif row["played"] != item["spec"]["seed"]:
                errors.append(name + " retried")
        a, b = item["native"], item["passaggi"]
        if "error" not in a and "error" not in b:
            item["sameMIDI"] = a["sha256"] == b["sha256"]
            if item["exact"] and not item["sameMIDI"]:
                errors.append("protected MIDI changed")
            if a["left"] != b["left"]:
                errors.append("left attacks changed in focus")
        print(item["name"], "exact" if item["exact"] else "observe",
              a.get("perBass", a.get("error")), b.get("perBass", b.get("error")),
              errors, flush=True)
    failed = [item["name"] for item in tests if item["errors"]]
    out = LOCAL / "passage_controls.json"
    out.write_text(json.dumps(dict(**info, failed=failed, cases=tests), indent=1) + "\n")
    print(out, len(tests), "pairs,", len(failed), "with failures")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
