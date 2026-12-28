"""Audit fitted values in the guarded R183 reader's shared models and data.

Counts refer to separate fitted tensors, including biases and genuine fitted
zeros. Structural padding, comparison arms, source examples and scaling
parameters do not count. The inactive column is a subset of count, not a
further contribution. This module reads files without importing player code.
"""

import json
from pathlib import Path

import numpy as np


def audit(root):
    root = Path(root)
    rows = []

    def check(condition, description):
        if not condition:
            raise ValueError(f"R183 base audit mismatch for {description}")

    def j(path):
        return json.loads((root / path).read_bytes())

    def source(path, *needles):
        code = (root / path).read_text(encoding="utf-8")
        for needle in needles:
            check(needle in code, f"{path} / {needle}")

    def npz(path):
        with np.load(root / path, allow_pickle=False) as data:
            return {key: data[key] for key in data.files}

    def size(value, *shape):
        a = np.asarray(value)
        check(a.shape == shape and np.isfinite(a).all(), (a.shape, shape))
        return int(a.size)

    def add(path, component, count, evidence, table=0, calibration=0, inactive=0):
        check((root / path).is_file(), path)
        check(0 <= inactive <= count, component)
        rows.append(dict(path=path, component=component, count=int(count),
                         table=int(table), calibration=int(calibration),
                         inactive=int(inactive), evidence=evidence))

    source("reader.py", "def round183(", "config.setdefault('cadences','mr09')")
    source("r023/core.py", "legacy06.perform(")
    source("legacy06.py", "piece = grips04.perform(**config)")
    source("grips04.py", "return play.perform(**config)",
           "adapter.ARM,grace_runtime.enabled,grace_runtime.use_prior='ornaments',True,False")
    source("play.py", "memory='tuned'", "params=selected() if policy=='best'",
           "controller=performer9.Player if memory in performer9.MODES",
           "baseline,hidden=hist.predict(x,state)")

    p = "models/history.npz"
    a = npz(p)
    shapes = dict(inp=(96, 18), bi=(96,), rec=(96, 32), bh=(96,),
                  skip=(40, 18), mem=(40, 32), score=(40, 21), bs=(40,),
                  out=(24, 40), bo=(24,))
    check(set(a) == set(shapes) | {"temperature"} and
          all(x.dtype == np.dtype("<f4") for x in a.values()), p)
    add(p, "Gesture history and readout", sum(size(a[k], *s) for k, s in shapes.items()),
        "history.predict in play._run uses 4,992 GRU coefficients and 3,864 readout "
        "coefficients. The scalar logit temperature is separate.",
        calibration=size(a["temperature"]))

    p = "models/reinforced.npz"
    a = npz(p)
    full = npz("models/full.npz")
    shapes = dict(strand=(4, 23), phrase=(7, 23), gesture=(24, 33), touch=(4, 33))
    check(set(full) == set(a) == set(shapes), p)
    for k, v in a.items():
        check(v.dtype == np.dtype("<f8") and np.array_equal(v, full[k] * 0.5), k)
    add(p, "Four reinforcement adjustments", sum(size(a[k], *s) for k, s in shapes.items()),
        "play.selected and play.choose use strand 4×23, phrase 7×23, gesture 24×33 "
        "and touch 4×33. Each feature vector includes its own intercept.")
    add("models/full.npz", "Unscaled reinforcement reference", 0,
        "Every array is exactly twice its counterpart in reinforced.npz. "
        "The released selector loads only the half-strength version.")

    p = "models/actions.json"
    d = j(p)
    source("history.py", "def codebook()", "((z-c)**2).sum(1).argmin()")
    add(p, "Gesture cluster centers", size(d["center"], 24, 14),
        "trajectories.fit learns 24 centers. history.observe compares the executed "
        "gesture against all 14 coordinates of each. play._run also uses these centers "
        "to score touch. Feature means and deviations are preprocessing.",
        calibration=size(d["mu"], 14) + size(d["sd"], 14))

    p = "models/profiles.npz"
    a = npz(p)
    check(set(a) == {"logmix", "bias", "center", "mu", "sd", "prior"}, p)
    source("play.py", "choose(book['logmix']", "book['bias'][profile]",
           "h[[0,1,4,6,8,13]]", "h=book['center'][profile]")
    add(p, "Phrase prior and gesture biases",
        size(a["logmix"], 7) + size(a["bias"], 7, 24),
        "play._run adds seven phrase log priors and 7×24 gesture-logit biases. "
        "The separate 24-value global prior is unused.")
    add(p, "Phrase profile centers", size(a["center"], 7, 18),
        "Seven fitted 18-coordinate centers are stored. play._run uses only coordinates "
        "0, 1, 4, 6, 8 and 13 for scoring. The other 7×12 are marked inactive. "
        "Means and deviations standardize the previous performance.",
        calibration=size(a["mu"], 18) + size(a["sd"], 18), inactive=7 * 12)

    p = "studies/repeats/tavern/context9.npz"
    a = npz(p)
    check(set(a) == {"live", "tails", "constant", "prefix_free", "means"}, p)
    source("performer9.py", "else weights['live']", "self.constant=weights['constant']",
           "self.w=self.base+adjustment", "p=m.probabilities(d,self.w,self.mode)",
           "p=m.calibrated(p,d,self.constant", "super().__init__(env,seed,mode,feel,0,None,edit)")
    source("choice9.py", "fixed=x+[0.]*36", "float(j==0)",
           "if intercept:x[:,1:]=0", "intercept=True")
    # These are structural zeros in the design, independent of training values.
    # Operations 0 and 1 have no pointer. Operations 2-6 require an earlier bar,
    # hence cannot be active when the pass index j is zero.
    mask = np.ones((7, 63), dtype=bool)
    mask[:2, 27:] = False
    mask[2:, 3] = False
    delta = npz("models/update9.npz")["delta"]
    for v in (a["live"], delta):
        size(v, 7, 63)
        check(not np.any(v[~mask]), "TAVERN structural mask")
    check(not np.array_equal(a["live"], delta), p)
    size(a["constant"], 7, 63)
    check(not np.any(a["constant"][:, 1:]), "intercept-only padding")
    size(a["tails"], 334, 6)
    add(p, "Earlier-bar operation and pointer", mask.sum(),
        "performer9.Player.advance uses choice9.design and live weights. Two "
        "operations use 27 features each. The five requiring an earlier source "
        "use 62 each because the first-pass flag cannot fire. Both masks exclude "
        "77 structural zeros from 7×63. The prefix-free control and evaluation "
        "means are excluded. The tail table contains 334 frequencies and five "
        "identifying fields per row.", table=len(a["tails"]))
    add(p, "Operation-only prior", size(a["constant"][:, 0], 7),
        "choice9.fit masks every slope in the constant fit. "
        "choice9.calibrated uses all seven intercepts, with 434 zero placeholders.")
    add("models/update9.npz", "Earlier-bar policy adjustment", mask.sum(),
        "train9.fit learned a separate additive correction. performer9.Player "
        "adds it to live before scoring. The same 2×27 + 5×62 coefficients count "
        "once per fitted tensor. Their computed sum is not another parameter set.")
    d = j("models/calibration9.json")
    check(set(d) == {"mix", "bias"}, "calibration9")
    add("models/calibration9.json", "Bar selector calibration", 0,
        "performer9.Player supplies a mixture fraction and a shift for silence "
        "to choice9.calibrated. These are final tuning values.", calibration=len(d))
    for file, key, reason in (
        ("models/recall.npz", "bc",
         "variation.Player loads this 6×35 matrix during initialization. "
         "performer9.Player replaces it before scoring and suppresses the old composer."),
        ("models/variation.npz", "adjustment",
         "performer9.Player explicitly passes adjustment zero to the legacy "
         "variation.Player initializer, bypassing the 6×35 correction."),
        ("models/dense.npz", "bc",
         "This older 6×35 fit has no loader in the selected reader."),
        ("studies/repeats/tavern/dense.npz", "bc",
         "variation.Player only selects this 6×35 transfer control with memory='transfer'."),
    ):
        size(npz(file)[key], 6, 35)
        add(file, "Earlier variation fit", 0, reason)

    p = "results/pitch.json"
    d = j(p)
    check(d["depth"] == 3 and any(v["coef"] == d["coef"] for v in d["alternatives"]), p)
    source("pitch.py", "self.coef=np.array(data['coef'],float)", "z=X@self.coef")
    source("figures.py", "model.transition('bass'")
    source("decisions.py", "model.treble(")
    add(p, "Conditional grip distribution", size(d["coef"], 91),
        "pitch.Grips.distribution uses the 91-term selected fit including fitted zeros. "
        "The alternative list repeats this vector and holds two shorter controls. "
        "decisions._ordinary uses 88 treble counts and figures.infer can consult 122 "
        "bass counts. The old line-transition counts are unused.",
        table=sum(len(v) for k, v in d["counts"].items() if k.startswith(("top", "bass"))))

    p = "models/decoration9.json"
    d = j(p)
    source("decoration9.py", "D=3", "np.pad(w,(0,len(NAMES)-d))",
           "def bias(env,k,context=False)")
    check(d["default"] == "time_only" and not any(d["coefficients"][3:]), p)
    add(p, "Discretionary upper motion", size(d["coefficients"][:3], 3),
        "play._run calls decoration9.bias with the time-only fit. An intercept and "
        "two duration terms precede twelve padding zeros. The experimental context "
        "fit is unused. The centered logit has one fitted offset for calibration.",
        calibration=size(d["center"]))

    p = "models/rhythm.json"
    d = j(p)
    source("tempo12.py", "raw=rhythm.pulse(dev,dv,x)")
    source("pulse9.py", "Discard V8's", "bias=forecast(weights,strong,step)")
    add(p, "Bass pulse and donor baseline", size(d["pulse"], 10) + size(d["baseline"], 9),
        "tempo12.Pulse.advance calls rhythm.pulse. Both regressions contribute, "
        "including the baseline subtracted from the donor. The residual scale is "
        "separate. pulse9 replaces the older four-term midpoint prediction. "
        "The residual banks and published timing observations are excluded.",
        calibration=size(d["donor_scale"]))
    p = "models/pulse9.json"
    d = j(p)
    add(p, "Upper subdivision placement", size(d["weights"], 3),
        "variation.Player.place calls pulse9.Player.shape. Three terms predict "
        "timing and prior_count sets pooling strength. The 183 residuals are samples.",
        calibration=size(d["prior_count"]))

    p = "timing.json"
    d = j(p)
    source("micro.py", "design(keys) @ model['curve']", "model['return'][int(keys[1]>keys[0])]")
    add(p, "Neighbor gesture timing", size(d["curve"], 55) + size(d["return"], 2),
        "adapter.moving and micro.shape use 55 curve coefficients and two fitted "
        "directional offsets for short returns. grips04 enables the ornament arm. "
        "The pairs-only seven-term fit, gavotte averages and residual curves are excluded.")

    p = "positions.json"
    d = j(p)
    source("priority.py", "sum(weights[k].get(n,0.) for n in names)")
    check([len(d[k]) for k in ("meter", "figure", "line")] == [122, 27, 94], p)
    add(p, "Ornament position contrasts", sum(len(d[k]) for k in ("meter", "figure", "line")),
        "priority_runtime.contrast uses priority.score to sum 122 meter, 27 figure "
        "and 94 line coefficients for active binary features.")
    p = "balance07.json"
    d = j(p)
    source("mr09.py", "predicted=probability(profile['weights'],x)")
    check(d["model"] == "role" and "offset" in d["weights"], p)
    add(p, "Cadence side selection", len(d["weights"]),
        "mr09._balance uses the role fit with its offset. The remaining numbers "
        "summarize evaluation groups.")
    p = "rules09.json"
    d = j(p)["layers"]["cadence"]
    check((d["pitch"]["mode"], d["rhythm"]["mode"]) == ("goal", "prior"), p)
    table = sum(len(values) for name, levels in (("pitch", 4), ("rhythm", 2))
                for group in d[name]["tables"][:levels] for values in group.values())
    add(p, "Cadence transition counts", 0,
        "mr09._place requests closing gestures. mr09.logp uses all four levels of "
        "pitch counts and the first two levels of rhythm counts. The other rhythm "
        "levels, separate division tables and transcribed examples are excluded.", table=table)

    p = "models/touches.npz"
    a = npz(p)
    check(a["x"].shape == (21, 9166) and a["keys"].shape == (29240, 2), p)
    add(p, "Indexed keyboard observations", 0,
        "compact_bank.rows restores 9,166 windows and 29,240 notes. Labels, "
        "distances, features, timing and source pointers describe observations.")
    for file, component, evidence in (
        ("models/touch.json", "Touch examples",
         "touch._model derives sampling weights from the source and contour "
         "frequencies of 2,910 rolls and 824 diminutions at load time."),
        ("models/strands.json", "Written strand library",
         "strands.line draws from 68 stored traces. The duration targets configure "
         "retrieval and do not form a trained scoring tensor."),
        ("models/longform.json", "Variation reward",
         "reinforce.reward uses this fit during training. The player does not call it when generating a reading."),
        ("models/motion.json", "Pacing reward",
         "motion.score supplies a training reward from target quantiles."),
        ("models/period_lines.json", "Historical line priors",
         "The guarded R183 graph has no loader for these counts and templates."),
        ("models/continuation.json", "Earlier continuation model",
         "The guarded R183 graph has no loader for these earlier alternative fits."),
        ("models/texture.json", "Earlier texture predictors",
         "chains23.hear uses the deterministic texture.listen observer only. "
         "It scores with chains23.json elsewhere, without calling texture.load."),
        ("gestures.json", "Performance timing draws",
         "grace_clock.draw samples measurements grouped by player."),
        ("contours04.json", "Ornament sources",
         "grace_runtime.replace enumerates thirteen transcribed contours."),
        ("markings.json", "Printed-mark control",
         "grips04.perform sets grace_runtime.use_prior to False, bypassing this model."),
        ("play.py", "Fixed sampling kernel and editorial offsets",
         "play.cdf_for includes 21 literal distance weights. No fitted origin is "
         "established for these or the hand-set playing offsets, so they are excluded."),
        ("rhythm.py", "Published inégales observations",
         "The Moelants means also appear in rhythm.json. They are published "
         "measurements used for interpolation, separate from fitted rhythm coefficients."),
        ("fingers15.py", "Reach constraints",
         "The MAX and RELAXED tables encode hand geometry for the solver."),
    ):
        add(file, component, 0, evidence)

    for file in (
        "ANSWER-CHECKS.json", "ANSWER-CREDITS.json", "BAR-CHECKS.json",
        "BAR-CREDITS.json", "BAR-SPLITS.json", "PERIOD-CREDITS.json",
        "REENTRY-CHECKS.json", "REENTRY-CREDITS.json", "credits09/rules-fit.json",
        "exercise-index.json", "inputs/marini.json", "inputs/walsh.json",
        "inputs/zefiro.json", "instrument/samples.json", "studies/blind9/manifest.json",
    ):
        add(file, "Supporting material", 0,
            "Evaluation, source attribution, example or manifest data. No fitted scoring terms.")
    return rows
