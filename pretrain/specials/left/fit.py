"""Fixed-budget supervised sign placement and conditional family prediction."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np

from extract import DATA, HERE, digest
import policy

ROWS = "b1ec2360477897111768d91f214a6fd55d1351718ad57b77e8b927d39ea16ab8"
SEED = 122222
NAMES = tuple(policy.features(48, 1, 0, 3))
WIDTH = {"constant": 1, "clock": NAMES.index("before_missing"),
         "rhythm": NAMES.index("in_repeat"), "full": len(NAMES)}


def vector(rows):
    return np.array([list(policy.features(**r["x"]).values()) for r in rows], dtype=float)


def softmax(x, weights):
    out = np.column_stack([np.zeros(len(x)), x @ weights.T])
    out = np.exp(out - out.max(axis=1, keepdims=True))
    return out / out.sum(axis=1, keepdims=True)


def regression(x, y, mass, classes, penalty):
    w = np.zeros((classes - 1, x.shape[1]))
    ridge = np.full_like(w, penalty)
    ridge[:, 0] = .25
    truth = np.eye(classes)[y]
    for _ in range(30):
        prob = softmax(x, w)[:, 1:]
        gradient = ((prob - truth[:, 1:])*mass[:, None]).T @ x + ridge*w
        blocks = []
        for i, p in enumerate(prob.T):
            blocks.append([(x.T * (mass*p*((i == j)-q))) @ x for j, q in enumerate(prob.T)])
        hessian = np.block(blocks) + np.diag(ridge.ravel())
        step = np.linalg.solve(hessian, gradient.ravel()).reshape(w.shape)
        w -= step
        if abs(step).max() < 1e-8:
            break
    assert np.isfinite(w).all() and abs(step).max() < 1e-6
    return [dict(zip(NAMES, row.tolist())) for row in w]


def index(rows, key):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[key(r)].append(i)
    return groups


def fit(rows, kind="full", shuffle=False):
    x = vector(rows)[:, :WIDTH[kind]]
    count = Counter(r["group"] for r in rows)
    mass = np.array([min(1., 600/count[r["group"]]) for r in rows])
    y = np.array([policy.CLASSES.index(r["label"]) for r in rows])
    if shuffle:
        rng = np.random.default_rng(SEED)
        for ids in index(rows, lambda r: r["file"]).values():
            y[ids] = rng.permutation(y[ids])
    marked = y > 0
    return dict(classes=list(policy.CLASSES),
                mark=regression(x, marked.astype(int), mass, 2, 4.),
                family=regression(x[marked], y[marked]-1, mass[marked], len(policy.CLASSES)-1, 3.))


def predict(x, model):
    def stage(rows):
        weights = np.array([[r.get(k, 0.) for k in NAMES] for r in rows])
        return softmax(x, weights)
    p = stage(model["mark"])
    return np.column_stack((p[:, 0], stage(model["family"])*p[:, 1:]))


def verify(model, rows, live=False):
    predicted = predict(vector(rows), model)
    api = (policy.score if live else lambda **x: policy.predict(model, policy.features(**x)))
    runtime = np.array([list(api(**r["x"]).values()) for r in rows])
    assert np.max(abs(predicted-runtime)) < 1e-12


def concordance(rows, y, score):
    pairs, wins = 0, 0.
    for ix in index(rows, lambda r: (r["file"], r["x"]["duration"])).values():
        marked = score[ix][y[ix]]
        plain = score[ix][~y[ix]]
        if len(marked) and len(plain):
            cmp = marked[:, None] - plain[None, :]
            pairs += cmp.size
            wins += (cmp > 1e-12).sum() + .5*(np.abs(cmp) <= 1e-12).sum()
    return dict(pairs=pairs, concordance=float(wins/pairs) if pairs else None)


def accounting(rows):
    return dict(attacks=len(rows), groups=len({r["group"] for r in rows}),
                marked_groups=len({r["group"] for r in rows if r["label"] != "plain"}),
                files=len({r["file"] for r in rows}), labels=Counter(r["label"] for r in rows))


def evaluate(rows, models):
    x = vector(rows)
    y = np.array([policy.CLASSES.index(r["label"]) for r in rows])
    groups = index(rows, lambda r: r["group"])
    results = {}
    for name, model in models.items():
        p = predict(x, model)
        marked = y > 0
        mark = -np.log(np.where(marked, 1-p[:, 0], p[:, 0]))
        family = -np.log(p[np.arange(len(y)), y] / (1-p[:, 0]))
        per_group = {g: float(mark[j].mean()) for g, j in groups.items()}
        conditional = [family[j][marked[j]].mean() for j in groups.values() if marked[j].any()]
        results[name] = dict(mark=float(np.mean(list(per_group.values()))),
                             pooled_mark=float(mark.mean()), predicted=float(1-p[:, 0].mean()),
                             family=float(np.mean(conditional)) if conditional else None,
                             brier=float(np.mean((1-p[:, 0]-marked)**2)),
                             by_work=per_group, **concordance(rows, marked, 1-p[:, 0]))
    reversals = [g for g in groups if results["full"]["by_work"][g] >= results["clock"]["by_work"][g]]
    return dict(**accounting(rows), results=results, reversals=reversals)


def summarize(by_source):
    summary = {}
    for m in next(iter(by_source.values()))["results"]:
        summary[m] = {k: float(np.mean([b["results"][m][k] for b in by_source.values()
                                        if b["results"][m][k] is not None]))
                      for k in ("mark", "family", "concordance")}
    beats = [k for k, b in by_source.items() if b["results"]["full"]["mark"] < b["results"]["clock"]["mark"]]
    passed = (len(beats) >= min(2, len(by_source)) and
              all(summary["full"]["mark"] < summary[k]["mark"] for k in ("constant", "clock", "shuffle")))
    return dict(mean=summary, improved=beats, placement_pass=passed,
                family_pass=summary["full"]["family"] < summary["constant"]["family"])


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")


def main(data, out):
    raw = (data / "rows.jsonl").read_bytes()
    assert digest(raw) == ROWS
    rows = [json.loads(r) for r in raw.splitlines()]
    before = ["PLAN.md", "sources.json", "policy.py", "extract.py", "fit.py"]
    report = dict(inputs={f: digest((HERE / f).read_bytes()) for f in before},
                  seed=SEED, corpus=ROWS, all=accounting(rows))
    for domain in ("keyboard", "ensemble"):
        subset = [r for r in rows if r["domain"] == domain]
        train = [r for r in subset if r["split"] == "train"]
        fixture = ([r for r in train if r["label"] != "plain"][:25]
                   + [r for r in train if r["label"] == "plain"][:175])
        verify(fit(fixture), fixture)
        models = {k: fit(train, k) for k in WIDTH}
        models["shuffle"] = fit(train, shuffle=True)
        sources = sorted({r["source"] for r in train})
        if len(sources) > 1:
            for s in sources:
                models["without_"+s] = fit([r for r in train if r["source"] != s])
        path = out / ("weights.json" if domain == "keyboard" else "ensemble.json")
        if domain == "keyboard":
            save(out / "clock.json", models["clock"])
            report["clock"] = digest((out / "clock.json").read_bytes())
        save(path, models["full"])
        save(data / (domain+"-controls.json"), models)
        models["full"] = json.loads(path.read_bytes())
        if path.resolve() == policy.WEIGHTS.resolve():
            policy.load.cache_clear()
        verify(models["full"], subset, live=path.resolve() == policy.WEIGHTS.resolve())
        study = report[domain] = dict(weights=digest(path.read_bytes()), train=accounting(train),
                                     by_source={s: accounting([r for r in train if r["source"] == s])
                                                for s in sources})
        for split in ("dev", "test"):
            held = [r for r in subset if r["split"] == split]
            study[split] = {s: evaluate([r for r in held if r["source"] == s], models)
                            for s in sorted({r["source"] for r in held})}
        study["summary"] = summarize(study["test"])
        print(domain, json.dumps(study["summary"]), flush=True)
    save(out / "checks.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    main(args.data, args.out)
