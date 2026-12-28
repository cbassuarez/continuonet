"""Static R183 audit of models/*.json bearing a number >= 10.

Use audit(Path(...)) against the extracted ZIP. No imports of the target,
weight updates, output files, training material or audio are needed. The
selected arrays are reached via reader.chains -> r024.arrival24.solve ->
r022.runtime.handle -> r023.core -> legacy06 -> grips04 -> play.perform
-> voice20.Player. Guarded requests allow school and omission controls.
Weights of the full selected scoring tensors are recorded even if the same
coefficient is multiplied more than once. The inactive subset reports
discarded heads, not identifiability or sample-dependent feature sparsity.
"""
from itertools import groupby
import json
from pathlib import Path
import re

import numpy as np


def _check(condition, detail):
    if not condition:
        raise ValueError(f"R183 numbered-model check failed for {detail}")


def _array(value, shape):
    arr = np.asarray(value, dtype=np.float64)
    _check(arr.shape == shape and np.isfinite(arr).all(), f"expected {shape}, read {arr.shape}")
    return arr


def _category(gaps):
    # division12.category, shared by scale13.train.
    if min(gaps) == max(gaps):
        return "equal"
    if gaps[-1] > max(gaps[:-1]):
        return "long_tail"
    if gaps[-1] < min(gaps[:-1]):
        return "short_tail"
    if gaps[0] > max(gaps[1:]):
        return "long_head"
    return "mixed"


def _kind(steps):
    # scale13.run, using its first-longest tie break. The two-beat
    # approach is an extra category in scale13.train.
    moves = [b-a for a, b in zip(steps, steps[1:])]
    n = start = offset = 0
    for sign, seq in groupby(moves):
        width = len(list(seq))
        if abs(sign) == 1 and width + 1 > n:
            n, start = width + 1, offset
        offset += width
    if n < 4:
        _check(moves in ([1, 1], [-1, -1]), "unexpected scalar exception")
        return "approach"
    if n == len(steps):
        return "scale"
    if 0 in steps[1:] and steps[-1] == 0:
        return "turnback"
    if not start:
        return "release" if abs(moves[n-1]) > 1 else "turnback"
    return "pickup" if n + start == len(steps) else "turnback"


def _priors(rows, scalar):
    # Collapse replicated table entries by the original training key.
    cells = {}
    for item in rows:
        gaps = item["written_ticks"]
        if scalar:
            key = min(len(gaps), 8), _kind(item["steps"]), _category(gaps)
            prior = item["timing_prior"]
        else:
            key = len(gaps), item["target_phase"], _category(gaps)
            prior = item["prior"]
        _check(0 < prior <= 1 and cells.setdefault(key, prior) == prior, key)
    return len(cells)


def audit(root):
    root = Path(root)
    data = {}
    for path in (root / "models").glob("*.json"):
        number = re.search(r"(\d+)$", path.stem)
        if number and int(number.group(1)) >= 10:
            data[path.stem] = json.loads(path.read_bytes())
    # Fail closed on a changed routing contract. These checks are in
    # addition to the caller's ZIP digest verification.
    guards = {
        "reader.py": ["def round183(", "chains = continuo", "Use the complete guarded player",
                      "set(opts) - {'school','omit'}"],
        "r022/runtime.py": ["config.get('lead','original') != 'original'",
                            "config.get('ninth','score') != 'score'"],
        "verify34.py": ["if 'ninth34'in cfg or 'bass34'in cfg:"],
        "play.py": ["cls=voice20.Player", "env.ornaments20=requested in ('ornaments','reading')"],
        "voice20.py": ["context20='full',clock20='full'", "else 'prefix'"],
        "voice11.py": ["independent=False", "post=True", "if late:z.update(forecast(True))",
                       "probs=self.forecast(i,rel,seconds,mute)['release']"],
        "voice12.py": ["depth=2", "z=.40*z+.60*meter12.predict"],
        "voice15.py": ["balance15=True", "return beats15.sample"],
        "cadence11.py": ["out[-1]=x@d['arrival'][:,-1]"],
        "r024/recall/recall24.py": ["boundary28.law(carry28.weights()['memory']"],
    }
    for path, needles in guards.items():
        text = (root / path).read_text()
        for needle in needles:
            _check(needle in text, f"{path} {needle}")

    result = []
    seen = {}

    def row(name, component, evidence, *blocks, table=0, calibration=0, inactive=0, padding=0, optional=False):
        _check(name in data, name)
        for block in blocks:
            key = block.shape, block.tobytes()
            _check(key not in seen, f"uncounted duplicate {name} / {seen.get(key)}")
            seen[key] = name
        count = sum(int(block.size) for block in blocks)
        _check(0 <= inactive <= count, name)
        result.append(dict(path=f"models/{name}.json", component=component,
                           count=count, table=int(table), calibration=int(calibration),
                           inactive=int(inactive), padding=int(padding), optional=optional,
                           evidence=evidence))

    # Unused packaged alternatives. A filename, model-selected flag, import
    # or helper call is insufficient to establish use in R183 scoring.
    excluded = {
        "answer27": "No R183 reader loads the three answer classifiers. The return breath uses r027/travel/wait27.py.",
        "bar26": "play._run switches to passage26 only on env.bar26, which the guarded Env never sets. Exclude local weights and example library.",
        "beats14": "voice15.sample_body always chooses beats15. beats14.predict supplies the implementation, using beats15 weights. Both older profiles excluded.",
        "carrier33": "line33 and legatura34 require nonoriginal lead or ninth. r022.runtime.handle rejects both and verify34.protected rejects direct ninth34. Exclude weights, center and scale.",
        "chains23": "support23 uses this classifier on the retired chain23 board only. R172 prepare uses dyad and release rules, bypassing the classifier.",
        "evidence10": "voice11.prepare calls poly10.prepare only with a due landing, which returns before the legacy evidence10 import.",
        "return24": "No R183 reader loads this re-entry study. r024/recall/recall24._hold uses boundary28 memory.",
        "support10": "voice11.support supersedes poly10.support. The legacy import and release classifier are unreachable.",
    }
    for name, why in excluded.items():
        row(name, "Excluded legacy model", why)

    # Learned right-hand policies in the inherited player chain.
    for name, field, n, label, source in (
        ("weave10", "delta", 18, "Voice interaction policy", "voice11.arrange adds the poly10 delta to the figure score"),
        ("player11", "delta", 62, "Ornament policy", "voice11.decide and voice13.decide use the delta. The 62-axis policy includes zero values produced by optimization"),
        ("policy12", "weights", 45, "Division policy", "voice12.choose12 and voice13.choose12 use w12"),
        ("policy13", "weights", 54, "Inflection policy", "voice13.adjust uses theta13"),
        ("policy14", "weights", 24, "Entry and exit policy", "voice14.decide14 uses weights14"),
        ("policy15", "weights", 10, "Line competition policy", "voice15.offer uses w15"),
        ("sixth19", "weights", 44, "Connected sixth chords", "decisions.grip_path and sixth19.posterior score marked 6/3 chains"),
    ):
        doc = data[name]
        _check(len(set(doc["axes"])) == n, name)
        row(name, label, f"{source}. One {n}-axis {field} vector. Exclude metadata and training settings.",
            _array(doc[field], (n,)))

    for name, heads in (("interaction11", ("move", "release", "entry")), ("late11", ("move", "entry"))):
        weights = data[name]["weights"]
        _check(len(weights) == len(heads), name)
        for head, (base, full) in zip(heads, weights):
            width = 5 if head == "move" else 4
            _array(base, (37, width))
            w = _array(full, (69, width))
            discarded = name == "interaction11" and head != "release"
            why = ("voice11.forecast computes this output, then prepare overwrites it with late11 and support keeps only release."
                   if discarded else "voice11.forecast supplies this head to guarded preparation or support.")
            row(name, f"{'Early' if name == 'interaction11' else 'Late'} {head}",
                f"{why} interaction11.predict uses the joint 69 x {width} matrix and excludes the independent 37-row fit.",
                w, inactive=w.size if discarded else 0)

    cad = data["cadence11"]
    _check(cad["axes"] == ["pulse", "peak_upper_keys", "spread_seconds", "release_fraction",
                           "early_support", "step_motion", "octave"], "cadence output order")
    row("cadence11", "Approach targets",
        "cadence11.Player computes 10 x 7. Peak upper keys and octave are recorded for the approach but used only at arrivals.",
        _array(cad["approach"], (10, 7)), inactive=20)
    row("cadence11", "Unpaired arrival targets",
        "cadence11.Player initializes 10 x 7 arrival predictions. Retain the fallback before hearing, e.g. same-bass tempo, and the unpaired octave.",
        _array(cad["arrival"], (10, 7)))
    row("cadence11", "Heard approach and arrival",
        "cadence11.prediction uses 17 x 7. It always replaces the 17-value octave column with the score-only octave. The seven scales are hand-set.",
        _array(cad["paired"], (17, 7)), inactive=17)

    for mode in ("acoustic", "midi"):
        row("beats15", f"Balanced {mode} timing",
            "beats15.sample uses one 23-feature ridge fit per bank. The continuo school samples both banks. Exclude individual player examples.",
            _array(data["beats15"][mode]["weights"], (23,)))

    row("boundary28", "Optional sustained-key recall",
        "r024/recall/recall24._hold selects the memory vector only on the remember path. Exclude seven alternative fits and penalties.",
        _array(data["boundary28"]["memory"]["weights"], (105,)), optional=True)

    breath = data["breath13"]["heads"]
    _check(list(map(len, breath)) == [9, 10, 17, 23], "breath")
    row("breath13", "Longer pulse context",
        "breath13.Pulse.advance uses heads[-1] only. The 9, 10 and 17 feature comparisons and residual example sequences are excluded.",
        _array(breath[-1], (23,)))
    tempo = data["tempo12"]
    _check(list(map(len, tempo)) == [16, 24, 32], "tempo")
    row("tempo12", "Local timing ensemble",
        "breath13.Pulse calls tempo12.Pulse.advance, averaging the 24 and 32 feature regressions. Exclude the 16 feature comparison.",
        _array(tempo[1], (24,)), _array(tempo[2], (32,)))
    meter = data["meter12"]["matrices"]
    _check(list(map(len, meter)) == [15, 47, 79], "meter")
    row("meter12", "Metrical context ensemble",
        "voice12.arrange pools 47 x 10 and 79 x 10. r056/shape56 also uses the first of these. Exclude masked depth zero.",
        _array(meter[1], (47, 10)), _array(meter[2], (79, 10)))

    space = _array(data["space12"], (26,))
    route = data["route14"]
    _check(space.tobytes() == _array(route["start"], (26,)).tobytes(), "route14.start copy")
    row("space12", "Late entry",
        "space12.estimate and route14.start share this exact 26-feature logistic fit. Count the vector once.", space)
    row("route14", "Gesture exit",
        "voice14.arrange uses route14.predict, 18 x 3. Exclude the duplicate start vector and the comparison rate.", _array(route["beta"], (18, 3)))

    inf = data["inflect13"]
    row("inflect13", "Inflection family",
        "voice13.prior13 calls inflect13.prior with the selected 4 x 17 matrix. Exclude written and played counts and example rows.",
        _array(inf["matrix"], (4, 17)))

    feather = data["feather13"]
    shape = _array(feather["profile"], (31,))
    _check(not shape[13:].any() and shape[12] != 0, "feather13.models padding")
    row("feather13", "Gesture rate and shape",
        "feather13._prediction uses a 16-value rate fit and 13-value profile. feather13.models pads the selected profile to 31. Donor residuals excluded.",
        _array(feather["rate"], (16,)), shape[:13], padding=18)

    gait = data["gait12"]
    pair = _array(gait["pair"]["w"], (6,))
    _check(not pair[1:].any() and gait["pair"]["beta"] == gait["run"]["beta"] == 0, "gait choices")
    row("gait12", "Pair, run and release timing",
        "gait12.fit_head and run_head select two intercepts, nine release coefficients and one release lag. Five pair slots and two unused lags are fixed zero. Three sets of 129 innovation quantiles are lookups.",
        pair[:1], _array(gait["run"]["w"], (1,)), _array(gait["release"]["w"], (9,)),
        _array([gait["release"]["beta"]], (1,)), padding=7,
        table=sum(_array(gait[k]["noise"], (129,)).size for k in ("pair", "run", "release")))

    orn = data["ornament11"]
    for name, k, width in (("play", 2, 3), ("kind", 5, 1)):
        full = _array(orn[name], (9, k))
        _check(not full[width:].any() and not full[1:, -1].any(), "ornament11 constrained entries")
        row("ornament11", f"Ornament {name}",
            f"ornament11._fit optimizes {width} x {k-1} coefficients. The last class retains a fixed log-frequency intercept. Exclude that reference and all padded slots.",
            full[:width, :-1], padding=full.size-width*(k-1))
    _check(len(orn["lengths"]) == 5 and 0 < orn["typical"] < 1, "ornament priors")
    lengths = _array(list(orn["lengths"].values()), (5, 3, 9))
    _check(not lengths[:, :, :2].any(), "ornament lengths")
    row("ornament11", "Smoothed lengths and prevalence",
        "ornament11.weight looks up five families by three duration groups and lengths 2 through 8. Exclude donors, impossible lengths and the unused prior. predict centers log odds with typical.",
        table=lengths[:, :, 2:].size, calibration=1)

    for name, n, k in (("opportunity20", 37, 3), ("signs20", 54, 5)):
        fit = _array(data[name]["full"], (n, k))
        _check(not fit[:, 0].any(), name + " reference column")
        row(name, "Contextual ornament choice",
            f"voice20.prepare and choice20.Archive.predict select full {n} x {k}. Exclude the fixed all-zero first class and static/recent controls. choice20.relative uses {k} empirical base rates.",
            fit[:, 1:], padding=n, calibration=_array(data[name]["rates"], (k,)).size)
    pulse = data["pulse20"]
    row("pulse20", "Attack and continuation timing",
        "voice20.step20 and prefix use gap_full and continue_full. small20 deliberately uses short_prefix. Exclude other ablations. Opening and moving contain residual quantiles.",
        _array(pulse["gap_full"], (26,)), _array(pulse["continue_full"], (30,)),
        _array(pulse["short_prefix"], (19,)),
        table=sum(_array(pulse[k], (33,)).size for k in ("opening", "moving")))

    figure = data["figura10"]
    row("figura10", "Contour affinity",
        "voice11.arrange uses poly10.options and figura10._rank. Eleven fitted log-linear coefficients plus a separate base mass per contour. The caller supplies no RNG for timing medoids.",
        _array(figure["beta"], (11,)), table=len({tuple(x["steps"]) for x in figure["shapes"]}))
    row("division12", "Written division timing prior",
        "division12.train saves prior[2] on each donor. Count one table entry per gap count, phase and rhythm category. Exclude donor examples and counts.",
        table=_priors(data["division12"], False))
    row("scale13", "Scalar timing prior",
        "scale13.train saves timing_prior per capped gap count, kind and rhythm category. Exclude raw scale counts and path examples.",
        table=_priors(data["scale13"]["paths"], True))
    row("flourish11", "Contour lookup weights",
        "flourish11.bank precomputes one smoothed transition score per contour, including reflected variants. Exclude timing examples, counts and generated note values.",
        table=len({tuple(x["steps"]) for x in data["flourish11"]["shapes"]}))
    row("groups15", "Regrouping templates",
        "group15.regroup and embedded use observed five-gap ratios, raw supports and examples. No fitted scoring array.")

    covered = {Path(item["path"]).stem for item in result}
    _check(covered == set(data), f"coverage mismatch {sorted(covered ^ set(data))}")
    return sorted(result, key=lambda item: (item["path"], item["component"]))
