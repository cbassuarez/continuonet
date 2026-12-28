"""Paired prepared-fourth experiment. Run in a fresh process as in resolution.md."""
from collections import Counter
from contextlib import contextmanager, nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from statistics import mean
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, capture, load
from passage_controls import cases
from speaking_controls import ring

CHECKPOINT = "4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2"
SPEAKER = "2b0b757d0186f0eb61214a3946b1d7e7a423b04c9e0e63ae5794ab0b139282ad"
TONALITIES = (
    "B2 E2 F#2", "C3 F2 G2", "D3 G2 A2", "Eb3 Ab2 Bb2", "E3 A2 B2", "F3 Bb2 C3",
    "G3 C3 D3", "A3 D3 E3", "Bb3 Eb3 F3", "B3 E3 F#3", "C4 F3 G3", "D4 G3 A3",
    "Eb4 Ab3 Bb3", "E4 A3 B3",
)
SEEDS = (23057, 71128, 19261, 42017)
SETTINGS = ((8, 1), (8, .75), (8, .5), (8, .25), (8, 0), (2, 1))


@contextmanager
def pilot(speaker):
    """Use the pinned proposal everywhere except a long, explicitly prepared 4–3."""
    original = speaker.plan

    def plan(p, i, events, amount):
        e, kb, row = p.env, p.kb, p.log[-1]
        s = e.sl[i]
        if (not e.carry[i] or i + 1 == len(e.sl) or s.text != "4"
                or e.sl[i + 1].text != "3" or e.parts[s.event] != [i, i + 1]
                or s.d < 4 or e.organ or row.get("simplified") or row.get("prior") is not None
                or row.get("action") != "base" or getattr(s, "arrival", None) == "phrygian"
                or i in kb.cad.starts or i in kb.cad.land or e.enter[i]
                or e.carry[i] != e.leave[i] or len(e.leave[i]) != 1 or len(e.enter[i + 1]) != 1):
            return original(p, i, events, amount)

        fourth, = e.carry[i]
        third, = e.enter[i + 1]
        held = {n["m"]: n for n in p.held if n["u"] > p.a}
        if ((fourth - s.b) % 12 != 5 or fourth - third not in (1, 2)
                or fourth not in held or held[fourth]["a"] >= p.a or held[fourth]["u"] != p.b):
            return
        # Only a newly placed fifth or doubled bass can lift. Every held
        # contact stays intact, including the fourth until its exact release.
        ranks = set(e.path[i])
        contacts = {m: (n["a"], n["u"], n["onset"], None)
                    for m, n in held.items() if m in ranks}
        if fourth not in contacts:
            return
        for j, (a, b, m, h, kind, _) in enumerate(events):
            if h != "R":
                continue
            if kind not in ("place", "spread") or m not in ranks or m in contacts:
                return
            contacts[m] = (a, b, kb.abs(a), j)
        fixed = speaker.commit34.promises(p.log)
        life = speaker.renew117.levels()
        free = [m for m in sorted(contacts) if m not in held and m != third
                and (m - s.b) % 12 in (0, 7) and m % 12 in s.pcs and m in life
                and fixed.get((contacts[m][0], m), 0) <= p.a]
        if not free:
            return

        # The pinned speaker's initial age weights and pulse. Stop after one
        # offer. The original renew() checks feasibility before commitment.
        rng, clock = Random(f"grip/{e.seed}/{i}"), Random(f"speak/{e.seed}/{i}")
        recent = [n["m"] for n in kb.notes[-12:] if n["hand"] == "R"][-2:]

        def age(m, tick):
            return (kb.abs(tick) - contacts[m][2]) / speaker.MS

        def remaining(tick):
            return max(min(kb.sec(b - tick), (life[m] - age(m, tick)) / 1000)
                       for m, (_, b, _, _) in contacts.items() if m in life)

        left = min((life[m] - age(m, p.a)) / 1000 for m in free)
        for tick in speaker.rhythm(p, i, amount, left * (.96 - .49 * amount), clock, remaining):
            if tick >= p.b - kb.ticks(.30):
                break
            choices = []
            for m in free:
                elapsed = age(m, tick)
                if elapsed < max(485, life[m] * (.50 - .29 * amount)) or kb.sec(contacts[m][1] - tick) < .22:
                    continue
                weight = elapsed / life[m]
                if recent and m == recent[-1]:
                    weight *= .15
                if len(recent) > 1 and m == recent[-2]:
                    weight *= .68
                choices.append((m, weight * rng.uniform(.53, 1.54)))
            if choices:
                m = max(choices, key=lambda item: item[1])[0]
                gap = kb.ticks(rng.uniform(.076, .140))
                if max(p.a, contacts[m][0]) < tick - gap:
                    return contacts, held, [(tick, m, gap)]

    with speaker.reader._LOCK, patch.object(speaker, "plan", plan):
        yield


def render(api, spec, trial):
    reader, plans = api["reader"], []
    read = reader.chains

    def observe(**kw):
        result = read(**kw)
        plans.append(result)
        return result

    policy = pilot(api["speaking"]) if trial else nullcontext()
    with patch.object(reader, "chains", observe), policy:
        take = capture(api, spec)
    # capture verified this exact plan against the MIDI hash and bridge notes.
    final = plans[-1]
    take["voicing"] = [slot["voicing"] for slot in final["structure"]]
    fingers = {(r["tick"], r["pitch"], r["hand"]): r["finger"]
               for r in final["fingering"]["assignments"]}
    for n in take["contacts"]:
        n["finger"] = fingers[n["tick"], n["m"], n["hand"]]
    return take


def compare(spec, x, y):
    assert x["played"] == y["played"] == spec["seed"]
    assert x["figures"] == y["figures"] == 2
    assert all(x[k] == y[k] for k in ("score", "bass", "voicing"))
    bass, start, length, _ = x["score"][2]
    a, b, c = round(start * 960), round((start + length / 2) * 960), round((start + length) * 960)
    fourth, = [m for m in x["voicing"][2] if (m - bass) % 12 == 5 and m - 1 in x["voicing"][3]]
    active = length == 8 and spec["florid"] > 0
    assert (x["sha256"] != y["sha256"]) == active

    def groups(take, hand="R", lo=0, hi=float("inf")):
        return sorted((n["tick"], n["end"], n["m"]) for n in take["contacts"]
                      if n["hand"] == hand and lo <= n["tick"] < hi)

    def protect(take):
        rh = groups(take)
        prep, = [(t, end, m) for t, end, m in rh if m == fourth and t < b and end > a]
        assert prep[0] < a and prep[1] == b
        assert (b, c, fourth - 1) in rh
        final, = [end for t, end, m in rh if t == c and m == fourth]
        seconds = [(n["on"], n["off"]) for n in take["contacts"] if n["hand"] == "R"
                   and (n["tick"], n["end"], n["m"]) in (prep, (b, c, fourth - 1))]
        assert len(seconds) == 2
        return prep, seconds, final

    assert protect(x) == protect(y)
    assert groups(x, hi=a) == groups(y, hi=a)
    assert groups(x, "L", hi=c) == groups(y, "L", hi=c)
    # The last tonic's performed tempo may change after the resolution.
    basslines = [[n for n in take["contacts"] if n["track"] == 0] for take in (x, y)]
    for old, new in zip(*basslines, strict=True):
        assert all(old[k] == new[k] for k in ("tick", "end", "m", "on"))
        assert old["tick"] == c or old["off"] == new["off"]
    tail_ms = (basslines[1][-1]["off"] - basslines[0][-1]["off"]) * 1000
    for hand in ("L", "R"):
        closing = [sorted(m for t, end, m in groups(take, hand, lo=c)) for take in (x, y)]
        assert closing[0] == closing[1]
    row = dict(text=spec["text"], seed=spec["seed"], amount=spec["florid"], fourth=fourth,
               baseline=x["sha256"], pilot=y["sha256"], active=active,
               line_changed=groups(x, lo=b, hi=c) != groups(y, lo=b, hi=c),
               close_changed=groups(x, lo=c) != groups(y, lo=c),
               left_changed=groups(x, "L", lo=c) != groups(y, "L", lo=c),
               last_bass_release_ms=round(tail_ms, 3))
    if not active:
        assert x == y
        return row

    old, new = [Counter((t, m) for t, _, m in groups(take, lo=a, hi=b)) for take in (x, y)]
    assert not old - new
    (tick, pitch), = (new - old).elements()
    assert (pitch - bass) % 12 in (0, 7) and pitch in x["voicing"][2]
    before, after = sorted((n for n in y["contacts"] if n["hand"] == "R"
                            and n["m"] == pitch and a <= n["tick"] < b), key=lambda n: n["tick"])
    assert old[before["tick"], pitch] == 1 and after["tick"] == tick
    gap = after["on"] - before["off"]
    assert gap >= .049 and before["end"] < tick

    def below(take):
        right = [n for n in take["contacts"] if n["hand"] == "R"]
        boundary, = [n["on"] for n in right if n["m"] == fourth - 1 and n["tick"] == b]
        return ring(right, take["bass"][2], boundary)["below"]

    return dict(row, support=(pitch - bass) % 12, offset=(tick - a) / 960, gap_ms=round(gap * 1000, 2),
                below=[below(x), below(y)], original=x["contacts"], treatment=y["contacts"])


def main():
    if not __debug__ or os.getenv("CONTINUONET_ROUND") != "120" or os.getenv("CONTINUONET_SPEAK") != "1":
        raise SystemExit("Use CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 and enable assertions")
    base = next(r["spec"] for r in cases() if r["name"] == "written-resolution")
    api, meta = load(None)
    digest = sha256(Path(api["speaking"].__file__).read_bytes()).hexdigest()
    assert meta["checkpoint"] == CHECKPOINT and digest == SPEAKER, (meta, digest)
    rows = []
    for pitches in TONALITIES:
        key, sub, bass = pitches.split()
        for seed in SEEDS:
            for host, level in SETTINGS:
                text = f"{key}*4 | {sub}*4 | {bass}:4-3*{host} | {key}*4"
                spec = dict(base, text=text, key=key[:-1], seed=seed, florid=level)
                try:
                    rows.append(compare(spec, render(api, spec, False), render(api, spec, True)))
                except Exception as exc:
                    raise RuntimeError((text, seed, level)) from exc
    report = dict(**meta, speaker=digest, exercise=base, rows=rows)
    LOCAL.mkdir(parents=True, exist_ok=True)
    (LOCAL / "resolution_test.json").write_text(json.dumps(report, separators=(",", ":")) + "\n")
    active = [r for r in rows if r["active"]]
    print(len(rows), "pairs", len(active), "with one renewal")
    print("Support intervals", Counter(r["support"] for r in active))
    print("Last bass release delta (ms)", *[f(r["last_bass_release_ms"] for r in active)
                                            for f in (min, max)])
    for amount in (1, .75, .5, .25):
        pairs = [r["below"] for r in active if r["amount"] == amount]
        print(amount, "mean seconds beyond RH lifetimes", *(round(mean(column), 4)
                                                           for column in zip(*pairs)),
              "improved", sum(x > y for x, y in pairs), "worse", sum(x < y for x, y in pairs))
    for k in ("line_changed", "close_changed", "left_changed"):
        print(k, sum(r[k] for r in rows))


if __name__ == "__main__":
    main()
