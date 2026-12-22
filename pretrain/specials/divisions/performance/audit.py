"""Diagnostic upper-register attacks at selected ACoRD sites, no fitting."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE.parents[1]), str(ROOT / "player")]
import acord14
import corpus
from fit_returns import DIGEST, inputs
from legacy.score import scores

ARCHIVE = ROOT / "local/work/acord.zip"
OUT = ROOT / "local/specials/divisions/performance"
FIFTH = {1: 0, 2: 6, 3: 2}
PAIRS = ((1, 128, 141), (2, 92, 58))
TERMINAL = ((1, 159, 141), (2, 124, 58))
# Investigative examples selected after inspecting the key stream. No test set.
EXAMPLES = [(1, "6974", 3, 128), (1, "6974", 3, 141), (1, "6974", 2, 128),
            (1, "6974", 2, 141), (2, "8780", 1, 42), (2, "8780", 5, 42),
            (2, "4054", 2, 42), (2, "6974", 2, 57), (2, "6974", 1, 57),
            (2, "8780", 4, 58), (2, "9404", 2, 58), (2, "8780", 5, 58),
            (2, "8780", 5, 124), (1, "9404", 1, 159), (1, "9404", 1, 141),
            (2, "6974", 4, 105), (2, "6974", 5, 105), (2, "8780", 2, 122)]
EXTRA = {(2, i) for i in (42, 43, 57, 58, 59, 105, 106, 122)}


def runs(upper):
    """Exploratory fast motion. Adjacent keys only, no skipped intervening contacts."""
    groups = []
    for k, p, t, _ in upper:
        if not groups or abs(p-prev) not in (1, 2, 3) or not 38 <= t-time <= 210:
            groups.append([])
        groups[-1].append(k)
        prev, time = p, t
    return [g for g in groups if len(g) >= 4]


def music():
    # Limit the legacy score parser to the three training works.
    raw = BytesIO()
    with ZipFile(ARCHIVE) as src, ZipFile(raw, "w") as dst:
        for f in src.namelist():
            if f.startswith("ACoRD") and f.endswith(("/001.musicxml", "/002.musicxml", "/003.musicxml")):
                dst.writestr(f, src.read(f))
    return {w: corpus.prepare(s, corpus.SIG[w]) for w, s in scores(raw).items()}


def read_rows(score):
    for (w, player, take), ns, original, idx, manual in inputs(ARCHIVE):
        assert w in {1, 2, 3}
        bass = set(idx.values())
        assert all(ns[j][0] == original[i][0] for i, j in idx.items())
        chains = acord14._chains(ns, bass)
        events = score[w]
        for a, b in zip(events, events[1:]+[None]):
            i, j = a["id"], b["id"] if b else None
            if i not in idx or (b and j not in idx):
                continue
            start, stop = idx[i], idx[j] if b else len(ns)
            on, end = ns[start][1], ns[stop][1] if b else None
            if b and not .115 < end-on < 6.5:
                continue
            floor = max(60, a["b"]+3)
            # The next score event may follow a written rest.
            ceiling = min(end-.050, on+ns[start][2]) if b else on+ns[start][2]
            upper = {k for k in range(max(start-16, 0), stop)
                     if k not in bass and ns[k][0] >= floor and on-.050 <= ns[k][1] < ceiling}
            paths = [seq for seq in chains if set(seq) <= upper]
            assert all(k not in bass for seq in paths for k in seq)
            def note(k):
                return [k, ns[k][0], round(1000*(ns[k][1]-on), 2), round(ns[k][2]*1000, 2)]
            keys = [note(k) for k in sorted(upper)]
            yield dict(work=w, player=player, take=take, event=i, measure=a["m"],
                       next_event=j, written_quarters=a["d"], bass=[note(start), note(stop) if b else None],
                       manual_bass=manual, upper=keys, fast_runs=runs(keys),
                       chains=paths, attacks=sum(map(len, paths)), onset=on,
                       rest_after_quarters=round(b["on"]-a["on"]-a["d"], 5) if b else None,
                       seconds=round(ceiling-on, 6), next_attack_seconds=round(end-on, 6) if b else None,
                       descent=a["do"] == -1, to_fifth=b["b"] % 12 == FIFTH[w] if b else None)


def stats(rows):
    hits = [r for r in rows if r["attacks"]]
    runs = [r for r in rows if r["fast_runs"]]
    return dict(eligible=len(rows), written_sites=len({(r["work"], r["event"]) for r in rows}),
                players=len({r["player"] for r in rows}), manual=sum(r["manual_bass"] for r in rows),
                hits=len(hits), hit_sites=len({(r["work"], r["event"]) for r in hits}),
                hit_players=len({r["player"] for r in hits}), manual_hits=sum(r["manual_bass"] for r in hits),
                chain_strikes=sum(r["attacks"] for r in rows),
                fast_run_hits=len(runs), fast_run_sites=len({(r["work"], r["event"]) for r in runs}),
                fast_run_players=len({r["player"] for r in runs}),
                fast_run_strikes=sum(sum(map(len, r["fast_runs"])) for r in runs),
                median_span_ms=round(median(r["seconds"] for r in rows)*1000, 1) if rows else None)


def compare(w, tonic, dominant, index):
    matched = [(r, index[w,p,t,dominant]) for (n,p,t,i), r in index.items()
               if n == w and i == tonic and (w,p,t,dominant) in index]
    assert matched and all(x["written_quarters"] == (4 if (w,tonic)==(2,124) else 2)
                           and y["written_quarters"] == 2 for x, y in matched)
    def contrast(pairs):
        return dict(tonic=stats([x for x,y in pairs]), fifth=stats([y for x,y in pairs]),
                    more_strikes=Counter("equal" if x["attacks"] == y["attacks"] else
                                         "fifth" if x["attacks"] < y["attacks"] else "tonic"
                                         for x, y in pairs))
    return dict(work=w, sites=[tonic,dominant], all=contrast(matched),
                manual=contrast([(x,y) for x,y in matched if x["manual_bass"]]),
                similar_times=contrast([(x,y) for x,y in matched
                                         if y["seconds"] and .8 <= x["seconds"]/y["seconds"] <= 1.25]),
                by_player={p: contrast([(x,y) for x,y in matched if x["player"] == p])
                           for p in sorted({x["player"] for x,y in matched})})


def main():
    score = music()
    assert set(score) == {1, 2, 3}
    rows = list(read_rows(score))
    index = {(r["work"], r["player"], r["take"], r["event"]): r for r in rows}
    assert len(index) == len(rows)
    assert len({k[:3] for k in index}) == 105
    assert all(len({k[1] for k in index if k[0] == w}) == 7 for w in score)
    assert all(len({k[2] for k in index if k[:2] == wp}) == 5 for wp in {k[:2] for k in index})
    raw = "".join(json.dumps(r, separators=(",", ":"))+"\n" for r in rows).encode()
    desc = {}
    for w, events in score.items():
        steps = [(a, b) for a,b in zip(events, events[1:]) if a["do"] == -1]
        desc[w] = dict(written=len(steps), to_home_fifth=sum(b["b"]%12 == FIFTH[w] for a,b in steps),
                       bass_spans=stats([r for r in rows if r["work"] == w and r["descent"]]))
    report = dict(archive=DIGEST, rows_sha256=sha256(raw).hexdigest(), takes=105,
                  descending_semitones=desc, pairs=[compare(*pair, index) for pair in PAIRS],
                  final_tonic_pairs=[compare(*pair, index) for pair in TERMINAL],
                  selected={f"{w}:{i}":stats([r for r in rows if (r["work"], r["event"]) == (w,i)])
                            for w,i in sorted(EXTRA)})
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/"contacts.jsonl").write_bytes(raw)
    (OUT/"examples.json").write_text(json.dumps([index[k] for k in EXAMPLES], indent=1)+"\n")
    (OUT/"report.json").write_text(json.dumps(report, indent=1)+"\n")
    print(desc)
    for pair in report["pairs"]:
        print(pair["sites"], pair["all"], pair["manual"], pair["similar_times"])
    print(report["selected"])


if __name__ == "__main__":
    main()
