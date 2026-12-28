"""Audit written and played viol meter on repeated pickups without changing the reader.

CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 .venv/bin/python -IB dev/practice/viol_phase_test.py
"""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import form_test
import preview
import upbeat_test

# Bar length, pulse, pickup length in quarters. Use these literal expectations
# independently of the player's conversion of meter to a duration.
GRID = {"3/2": (6, 2., 1), "6/8": (3, 1.5, .5)}


def training(player):
    """Check source pins, published beat fields and counts for the two meters."""
    from fit_time import BASE, PERF, RESERVE, SCORE
    from fit_meter import pairs
    from opportunity import pulse

    time = player.bank("time")
    rhythm = player.bank("rhythm")
    for path in (SCORE, PERF):
        assert sha256(path.read_bytes()).hexdigest() == time["sources"][str(path.relative_to(BASE))]
    assert rhythm["source"] == time["sources"]["score/rows.jsonl"]
    assert player.bank("divisions")["inputs"]["local/rhythm/micro-05/performance/cells.jsonl"] == (
        time["sources"]["performance/cells.jsonl"])
    performance = Counter(r["meter"] for r in map(json.loads, PERF.open()))
    written = [r for r in map(json.loads, SCORE.open()) if r["group"] not in RESERVE
               and not r["tie_uncertain"] and r["beat"] < r["meter_q"] and r["code"] != "other"]
    cells = defaultdict(lambda: [0, 0])
    for group, _, ctx, dotted in pairs():
        if group not in RESERVE:
            cells[ctx[2]][dotted] += 1
    report = {}
    for meter, (width, unit, _) in GRID.items():
        rows = [r for r in written if r["timesig"] == meter]
        assert rows and pulse(meter) == unit
        for r in rows:
            assert (r["meter_q"], r["beat_unit"]) == (width, unit)
            beat = r["beat"]
            assert r["beat_index"] == int(beat // unit)
            assert abs(r["beat_phase"] - beat % unit / unit) < 1e-6
            x = player.features(r["d"], .75 * r["d"], beat, meter)
            assert x[1:3] == [r["strong"], r["on_beat"]]
        actual = {k: v for k, v in rhythm["counts"].items()
                  if k.startswith(meter + ":") and k.count(":") == 2}
        assert actual == {k: v for k, v in cells.items() if k.startswith(meter + ":")}
        report[meter] = dict(signHosts=len(rows), movements=len({r["name"] for r in rows}),
                             pickupHosts=sum(r["pickup"] for r in rows),
                             misalignedIfElapsed=sum(r["beat"] != r["t"] % width for r in rows),
                             keyboardCells=performance[meter], writtenPairs=actual)
    return report


def expected(c):
    """Read the bars directly from the written text, keeping partial bars joined."""
    width, unit, head = GRID[c["meter"]]
    parts = c["text"].split("|")
    duration = lambda word: Fraction(word.split("*")[1])
    words = [bar.split() for bar in parts]
    assert [sum(map(duration, bar)) for bar in words] == (
        [head] + [width] * (len(words) - 2) + [width - head])
    notes = sum(words, [])
    t = first = 0
    for count in c["form"]["counts"]:
        start = t
        assert duration(notes[first]) == head
        for event in range(first, first + count):
            word = notes[event]
            n = word.count("-") + 1
            d = duration(word) / n
            for part in range(n):
                bar, beat = divmod(t - start + width - Fraction(head), width)
                yield dict(event=event, part=part, t=float(t), d=float(d), beat=float(beat),
                           bar=bar, strong=beat == 0, pulse=beat % unit == 0)
                t += d
        assert (t - start) % width == 0
        first += count
    assert first == len(notes)


def observe(api, c, history, prior):
    """Tap the actual opportunities, learned features, bow accents and replay bar."""
    player = api["string_player"]
    meter = c["meter"]
    width, unit, head = GRID[meter]
    plan, offer = player.Returns.plan, player.ornament
    play, features, contexts = player.viol_gesture.play, player.features, player.contexts
    rows = []

    def grip(memory, current, previous, s, *args):
        response = plan(memory, current, previous, s, *args)
        rows.append(dict(event=s.event, part=s.part, t=s.t, d=s.d, beat=s.beat, bar=memory.bar))
        return response

    def proposed(s, seconds, signature, *args, **kwargs):
        assert signature == meter and s.beat == rows[-1]["beat"]
        rows[-1]["seconds"] = seconds
        proposal = offer(s, seconds, signature, *args, **kwargs)
        rows[-1]["offer"] = proposal and proposal["kind"]
        return proposal

    def host(d, seconds, beat, signature):
        row = rows[-1]
        assert signature == meter and (d, beat) == (row["d"], row["beat"])
        x = features(d, seconds, beat, signature)
        row["hostFlags"] = x[1:3]
        return x

    def pair(style, signature, beat, span):
        row = rows[-1]
        assert signature == meter and style == c["style"] and span == 1.
        assert beat == row["beat"] + row["d"] - span
        ctx = contexts(style, signature, beat, span)
        phase = round(beat % unit / unit, 5)
        assert ctx[2] == f"{meter}:{span/unit:.4g}:{phase}"
        assert ctx[3] == ctx[2] + (":interior" if beat else ":strong")
        counts = player.bank("rhythm")["counts"]
        row.update(pairBeat=beat, cell=ctx[2], cellCount=sum(counts.get(ctx[2], [])))
        # Four levels of smoothing stop at strong/interior. The style label
        # is currently a fifth context outside the runtime forecast.
        probability = .5
        for key in ctx[:4]:
            even, dotted = counts.get(key, (0, 0))
            probability = (dotted + 12 * probability) / (even + dotted + 12)
        row["writtenDotted"] = probability
        return ctx

    def bowed(*args, **kwargs):
        rows[-1]["strong"] = kwargs["strong"]
        return play(*args, **kwargs)

    with patch.object(player.Returns, "plan", grip), patch.object(player, "ornament", proposed), \
            patch.object(player, "features", host), patch.object(player, "contexts", pair), \
            patch.object(player.viol_gesture, "play", bowed):
        # This also verifies the independent keyboard clock across all cuts.
        result = upbeat_test.observed(api, c, width - head, prior=prior, history=history)
    sections = result["trace"]["sections"]
    assert all(bool(s["bowReturn"]["previous"]) == bool(s["previous"]) for s in sections)
    for row, ref, g in zip(rows, expected(c), result["trace"]["grips"], strict=True):
        assert all(row[k] == ref[k] for k in row if k in ref), (row, ref)
        assert (g["event"], g["part"]) == (ref["event"], ref["part"])
        if "hostFlags" in row:
            assert row["hostFlags"] == [ref["strong"], ref["pulse"]]
        if "cell" in row:
            assert row["cellCount"] > 0
        d = g["division"]
        row["issued"] = d and d["kind"]
        if d and d["kind"] == "return":
            assert row["cell"] == d["phase"] and d["split"] == .5
            assert row["writtenDotted"] == d["generalPairDotted"]
            quarter = row["seconds"] / ref["d"]
            assert abs(d["on"] - g["at"] - row["seconds"] + quarter) < 1e-7
            assert abs(d["back"] - d["on"] - quarter * d["split"]) < 1e-7
            for m, t in [(d["pitch"], d["on"]), (g["pitches"][0], d["back"])]:
                assert any(k == m and abs(on - t) < 1e-7 for k, on, _, _ in result["notes"])
    report = dict(meter=meter, phase=width-head, opportunities=sum("hostFlags" in r for r in rows),
                  pairCalls=sum("cell" in r for r in rows), returns=sum(r["issued"] == "return" for r in rows),
                  changedIfElapsed=sum(r["beat"] != r["t"] % width for r in rows),
                  changedPulseIfElapsed=sum((r["t"] % unit == 0) != bool(r["hostFlags"][1])
                                            for r in rows if "hostFlags" in r),
                  changedPhaseIfHost=sum(r["pairBeat"] % unit != r["beat"] % unit
                                         for r in rows if "cell" in r),
                  slots=len(rows), sections=[s["bowReturn"] for s in sections], rows=rows)
    assert report["opportunities"] and report["returns"]
    print({k: v for k, v in report.items() if k not in ("sections", "rows")})
    return result["join29"], report


def main():
    assert __debug__ and preview.ROUND == "120" and preview.WRITTEN
    snapshot = preview.snapshot()
    with patch.object(preview, "snapshot", return_value=snapshot):
        api = form_test.bridge("viol")
    info = snapshot[1]
    context = dict(modules=api["modules"], instrument="viol", seed=71102)
    cases = json.loads(subprocess.check_output(["node", HERE / "form_test.mjs", "--context"],
                                               cwd=form_test.ROOT, input=json.dumps(context), text=True))
    # Separate original control. No 6/8 pickup dance in this catalogue.
    compound = upbeat_test.example("AABB", dict(
        A="G2*0.5 | C3*1.5 F3*1.5 | D3*1 G2*2 | C3*2.5",
        B="E3*0.5 | F3*1.5 D3*1.5 | G2:7*1.5 G2*1.5 | C3*2.5"), "6/8", "gigue", 71102)
    compound.update(instrument="viol", bpm=74)
    report = dict(session=info["session"], checkpoint=info["checkpoint"],
                  training=training(api["string_player"]), takes={})
    for name, c in (("Courante", cases["Courante"]), ("compoundControl", compound)):
        history = ([], [], [])
        lead = " ".join(c["text"].replace("|", " ").split()[:2])
        first = dict(c, finish=lead, continuation=dict(after=None, keep=sum(c["form"]["counts"])))
        cut, before = observe(api, first, history, "")
        second = dict(c, continuation=dict(after=cut["after"], keep=None))
        end, after = observe(api, second, history, "AABB")
        assert end["before"] == cut["after"]["digest"]
        report["takes"][name] = [before, after]
    path = form_test.ROOT / "local/instrument_practice" / ("viol_phase_" + info["session"][:12] + ".json")
    path.write_text(json.dumps(report) + "\n")
    print(path)


if __name__ == "__main__":
    main()
