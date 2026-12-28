"""Audit the R183 numbered and playing modules without importing player code.

count covers each selected predictor once, including its transformed biases.
inactive is a subset of count whose output is dropped before a decision.
optional distinguishes explicit experiment controls from ordinary performance
(including continuations). It is not a claim about which paths a song takes.
table describes stored masses in selected empirical distributions, before
per-request masks. calibration covers non-quantization preprocessing, fitted
tuning and measured guards. None of these are included in count.
"""
import ast
import base64
import hashlib
import json
from pathlib import Path
import struct

import numpy as np


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _size(x, *shape):
    a = np.asarray(x)
    _require(a.shape == shape and a.dtype.kind in "fiu" and np.isfinite(a).all(),
             f"Expected finite numeric shape {shape}, got {a.shape}")
    return a.size


def _literal(path, variable):
    tree = ast.parse(path.read_text(encoding="utf8"))
    node, = [s.value for s in tree.body if isinstance(s, ast.Assign)
             and any(isinstance(v, ast.Name) and v.id == variable for v in s.targets)]
    return ast.literal_eval(node)


def _mass(rows):
    total = 0
    for row in rows:
        _require(min(row) >= 0 and abs(sum(row) - 1) < 1e-5, "Invalid probability table")
        total += len(row)
    return total


def audit(root):
    root = Path(root)
    manifest_path = 'r183/manifest.json'
    doc = json.loads((root / manifest_path).read_bytes())
    pin = "1451f4af646718c0e85b6285dea1b4ac533ead35d93c51784caf3b196cb63522"
    digest = lambda data: hashlib.sha256(data).hexdigest()
    files = doc['files']
    _require(digest(json.dumps(files, sort_keys=True, allow_nan=False).encode()) == doc['sha256'] == pin
             and doc['entry'] == "reader.round183", "Expected the R183 reader manifest")
    scope = {p for p in files if p.startswith('playing/') or (p[0] == 'r' and p[1:4].isdigit() and p[4:5] == '/')}
    for name in scope:
        _require(digest((root / name).read_bytes()) == files[name], f"Changed R183 asset {name}")
    rows = []

    def add(path, component, evidence, count=0, *, table=0, calibration=0, inactive=0, optional=False):
        _require(0 <= inactive <= count, f"Invalid inactive count in {path}")
        rows.append(dict(path=path, component=component, count=int(count), table=int(table),
                         calibration=int(calibration), inactive=int(inactive), optional=optional,
                         evidence=evidence))

    def data(path):
        return json.loads((root / path).read_bytes())

    p = 'r022/cadence/weights.json'
    c = data(p)
    _require(c['selected'] == 'adapted', p)
    def network(name, width):
        w, b, v, a = c['models'][name]
        return _size(w, width, 20) + _size(b, 20) + _size(v, 20, 3) + _size(a, 3)
    add(p, "Cadence contour", "r022/runtime.py routes cadence to cadence/worker._install and "
        "policy.predict. Selected adapted fit is 42×20 + 20 + 20×3 + 3. Three weighted class "
        "priors center these scores. See round022/cadence/fit.py.", network('adapted', 42),
        table=_mass([c['prior']]))
    add(p, "Cadence comparison fits", f"Excluded frozen predecessor ({network('frozen', 42)}) "
        f"and clock control ({network('clock', 8)}). policy.inspect records the clock forecast, "
        "but only the duration comparison asks it to decide.")
    p = 'r022/gesture/gesture22.json'
    g = data(p)
    _require(not g['automatic'] and not any(g['gates'].values()), p)
    n = _size(g['model']['choice'], 4, 13) + _size(g['model']['timing'], 2, 14)
    add(p, "Opening demonstration", f"gesture22.apply logs choice and timing ({n} coefficients). "
        "All gates are off. Explicit gestures use _proposal without those fits.")
    normalizers = {}
    for name, width, reason in (
        ('current.int8', 22, "r029/join29.layout scores continuation grips from the current posture"),
        ('recent', 44, "r024/phrasing24.select scores explicit clause offers via join24.predict. "
                       "Movement traces alone would not justify counting it")):
        p = 'r022/movement/weights/' + name + '.npz'
        with np.load(root / p, allow_pickle=False) as z:
            n = _size(z['W'], width, 4) + _size(z['b'], 4)
            _require(len(z['features']) == width and len(z['classes']) == 4, p)
            if width == 22:
                _size(z['q_W'], 1, 4)
                _size(z['q_b'], 1)
            for key in ('mean', 'scale'):
                _size(z[key], width)
                if width == 22:
                    normalizers[key] = z[key]
                else:
                    _require(np.array_equal(z[key][:22], normalizers[key]), p)
        add(p, "Movement " + name, reason + f". movement22.forward uses {width}×4 + 4. "
            "Count the shared first 22 means and deviations once across both fits. "
            "Exclude all quantization multipliers.", n, calibration=44, optional=width == 44)

    p = 'r023/phrases/phrases23.py'
    _require(not _literal(root / p, 'GATE')['enabled'], p)
    add(p, "Interior landing audit", f"reader.round183 calls audit after the solve. "
        f"The disabled proposal gate leaves all {_size(_literal(root / p, 'WEIGHTS'), 23)} "
        "embedded coefficients diagnostic only.")
    p = 'r023/practice/practice23.json'
    model = data(p)
    _require(model['selected'] == 'joint', p)
    _require(_size(model['weights'], 6) and not any(model['weights'][3:]), p)
    add(p, "Ranked allocation", "r023/placement.allocate uses the joint fit when "
        "distribution=ranked. round023/practice/fit.py trains columns 0, 1 and 2 "
        "only. The last three slots are padding for the alternative context arm.",
        _size(model['weights'][:3], 3), optional=True)

    def sign(d, width):
        return _size([list(row.values()) for row in d['mark'] + d['family']], 4, width)
    p = 'r024/bank/lower.json'
    lower = data(p)
    add(p, "Lower ornament", "r104/bass104.options and r024/bank/turn24.apply use "
        "policy.predict, one mark logit and three family logits × 42 including bias.", sign(lower, 42))
    p = 'r024/bank/lower_clock.json'
    add(p, "Lower ornament denominator", "r104/bass104.options divides the lower forecast by "
        "this clock forecast before sampling. All four × 12 coefficients enter the odds "
        "through the two softmax functions.", sign(data(p), 12))
    p = 'r024/bank/transfer.json'
    t = data(p)
    _require(t['family'] == lower['family'] and t['mark'] != lower['mark'] and sign(t, 42) == 168, p)
    add(p, "Transfer comparison", "turn24.apply uses transfer only on explicit rank override. "
        "Its 126 family coefficients equal lower.json and its 42 mark coefficients are an alternate fit.")
    p = 'r024/bank/returns.json'
    add(p, "Lower turn timing", "safe24.rhythm uses only four lower timing estimates. "
        "Other groups and counts are observations.", calibration=_size(data(p)['lower']['timing_ms'], 4))
    p = 'r024/closing/clock.json'
    t = data(p)
    _require(not t['enabled'], p)
    add(p, "Closing clock audit", "ledger24.record describes finished events. "
        "closing24.predict has a disabled timing correction. Excluded meter and duration fits "
        f"({_size(t['meter'], 16) + _size(t['duration'], 10)}) and their intervals.")
    p = 'r024/join/join24.json'
    t = data(p)
    f = t['fitted']
    _require(t['kept'] == 'calibrated' and f['block'] == 'current', p)
    add(p, "Clause breath split", "phrasing24.select → join24._conditional uses 22 coefficients "
        "and an intercept. Temperature and two normalizer vectors are separate. Pooled is a control.",
        _size(f['coef'], 22) + _size(f['intercept']),
        calibration=_size(f['mean'], 22) + _size(f['scale'], 22) + _size(t['temperature']), optional=True)

    p = 'r025/dances/dance25.json'
    dances = data(p)
    probs = [r['p'] for meter in dances['meters'].values() for task in ('density', 'renew')
             for r in [meter[task]['base'], *meter[task]['context'].values()]]
    add(p, "Bar context", "bar25.estimate uses meter and prior-bar density and renewal "
        "distributions for upper=context. Omit source-specific examples and descriptive targets.",
        table=_mass(probs), optional=True)
    p = 'r025/opening/touch25.json'
    opening = data(p)
    add(p, "Opening history", "execute25.policy selects long by default for opening requests. "
        "touch25.observation uses the clock fit to form history residuals. "
        "Four classes × (19 + 4) including biases, with one measured spread width.",
        _size(opening['long'], 4, 19) + _size(opening['clock'], 4, 4),
        calibration=_size(opening['width']), optional=True)
    add(p, "Opening controls", "Excluded last and recent comparison fits "
        f"({_size(opening['last'], 4, 9) + _size(opening['recent'], 4, 14)}).", optional=True)
    p = 'r025/returns/returns25.json'
    ret = data(p)
    add(p, "Return contrast", "echo25._decision uses returns25.predict's delta_logit on an "
        "explicit visible repeat without state. Four centering coefficients and one learned slope. "
        "The automatic gate is off. A state request replaces this tilt.",
        _size(ret['score'], 4) + _size(ret['slope']), optional=True)
    add(p, "Return comparison", f"The {_size(ret['recent'], 7)} recent coefficients affect "
        "reported probabilities but never delta_logit. echo25.adjust only applies the tilt.",
        optional=True)
    p = 'r027/state.bin'
    raw = (root / p).read_bytes()
    pos = n = 0
    for count in (80, 80, 256, 16):
        scale, *q = struct.unpack_from(f'<d{count}b', raw, pos)
        _require(0 < scale < np.inf and min(q) >= -127, p)
        n += len(q)
        pos += 8 + len(q)
    _require(pos == len(raw), p)
    add(p, "Recurrent return memory", "memory27.weights and track26.Track read W,G,U,v as "
        "5×16 + 5×16 + 16×16 + 16 signed codes. Four binary64 multipliers excluded. "
        "memory42.correction, measured30 and explicit state requests share one fit.", n)

    p = 'r033/pulse33.json'
    total = controls = 0
    _require(set(data(p)) == {'CP', 'SG'}, p)
    for group, family in data(p).items():
        for head, height, width in (('next', 3, 21), ('third', 1, 24)):
            matrix = family['full'][head]
            total += _size(matrix, height, width)
            if group == 'CP':
                # pulse33.vector column 1 is the 12/8 flag. pulse33.family
                # selects CP strictly in 3/4, so it is always zero here.
                _require(not np.any(np.asarray(matrix)[:, 1]), p)
                total -= height
            controls += _size(family['history'][head], height, width - 10)
            for row, (b, scale, codes) in zip(matrix, family['i8'][head]['rows'], strict=True):
                _require(row[0] == b and np.array_equal(np.rint(np.array(row[1:]) / scale), codes), p)
    add(p, "Dance pulse", "music33.select maps upper=dance to full. pulse33.predict uses "
        "two meter families × (3×21 + 24) minus four structurally zero 12/8 flags in the 3/4 family.", total, optional=True)
    add(p, "Dance controls", f"Excluded {controls} title-free history coefficients and the "
        "dance8 re-encoding. All byte slopes and retained intercepts match the full fits.", optional=True)
    p = 'r038/learning/rank38.json'
    t = data(p)
    _require(np.array_equal(np.rint(np.array(t['float']) / t['scale']), t['signed']), p)
    add(p, "Arrival answer", "answer38.planned selects byte on answer requests. "
        "rank38.score uses 21 signed slopes and a bias. Its float slopes are the same fit.",
        _size(t['signed'], 21) + _size(t['bias']), optional=True)
    p = 'r045/hand45.json'
    t = data(p)
    n = 0
    for w, b, dim, width in [('w', 'b', 75, 32), ('v', 'c', 32, 30)]:
        codes = np.frombuffer(bytes.fromhex(t[w]), dtype=np.int8).reshape(dim, width)
        _size(t[w+'s'], width)
        n += codes.size + _size(t[b], width)
    add(p, "Turn fingering", "join29.linked → turn45.plan → fingers45.choices. "
        "Hex signed codes 75×32 + 32×30 and 32 + 30 float biases. "
        "Exclude 62 scale factors. Trained in round045/learn/fit.py.", n)
    p = 'r049/gaps49.json'
    atoms = data(p)['atoms']
    _size(atoms, 12, 3)
    add(p, "Rising stroke", "rise49.choose via strokes24 uses 12 cell masses for rise. "
        "Exclude the 24 representative width and split values.", table=_mass([[a[0] for a in atoms]]),
        optional=True)

    for path in ('r053/editions.json', 'r053/pulses.json', 'r054/credits54.json'):
        add(path, "Source records", "Provenance or training counts. No prediction parameters.")
    p = 'r054/closing54.json'
    t = data(p)
    _require('weights' not in t, p)
    add(p, "Ending probabilities", "perform54.choose → closing54.forecast uses a three-way "
        "prior. Exclude spread54's four examples of two gaps each.", table=_mass([t['prior']]))
    p = 'r054/rhythm54.json'
    t = data(p)
    names = ('0121', '1012', '1210', '2101')
    add(p, "Roll contours", "pattern54.cycle draws from four named rotations. Exclude other "
        "contours, unused rates and fixed copy probability per round054/rhythm/bundle.py.",
        table=_size([t['contour'][k] for k in names], 4))
    p = 'r056/pulse56.json'
    t = data(p)
    _size(t['scale'], 10)
    add(p, "Compound pulse", "voice12 uses shape56.logits on grouped meters. "
        "38×10 signed slopes and intercepts including the first constant-feature row.",
        _size(t['matrix'], 38, 10))
    p = 'r059/pace59.json'
    add(p, "Shake pacing", "free59.shake uses two medians and two lower quartiles "
        "from round059/fit.py.", calibration=sum(_size(v['ms'], 2) for v in data(p).values()))
    p = 'r060/motor.json'
    t = data(p)
    add(p, "Arpeggiation pace", "round060/recordings/fit.py fits a pooled intercept and a "
        "pace intercept and slope. motion60.gap and motor63.gap use all three in the "
        "centered prediction. Exclude byte scales. Median, IQR and three span quartiles "
        "calibrate the gesture.", _size(t['pooledByte'], 1) + _size(t['paceByte'], 2),
        calibration=_size(t['centerMs']) + _size(t['iqrMs']) + _size(t['spanQuartiles'], 3))
    p = 'r061/arrival61.py'
    _require('0.45429 <=' in (root / p).read_text(), p)
    add(p, "Arrival cutoff", "One empirical lower duration fraction in arrival61.py, "
        "traced to pooled observations in round061/verify.py. No fitted predictor.", calibration=1)
    p = 'r062/group62.json'
    t = data(p)
    _require(t['rule'] == 'history', p)
    add(p, "Attack groups", "motion62, entry65 and heard165 share law62.forecast. "
        "The selected history logit has 30 signed coefficients including its intercept.",
        _size(t['codes'], 30))
    p = 'r063/pace63.json'
    t = data(p)
    add(p, "Continued pace", "motor63.gap reuses R060, with a separate measured center "
        "and IQR.", calibration=_size(t['centerMs']) + _size(t['iqrMs']))
    p = 'r064/line64.json'
    t = data(p)['params']
    dimensions = dict(U=(16, 16), V=(16, 3), W=(12, 16), a=(3,), b=(16,))
    _require(set(t) == set(dimensions), p)
    add(p, "Melodic direction", "guide64 and move155 call law64.forecast. The recurrent "
        "model uses 12×16 + 16×16 + 16×3 weights and 16 + 3 biases, signed codes only.",
        sum(_size(t[k]['q'], *dims) for k, dims in dimensions.items()))
    p = 'r065/onset65.json'
    t = data(p)
    _require(t['depth'] == 0, p)
    add(p, "Group size", "entry65.choice uses both size65.forecast logits. Join and "
        "triple each have an intercept and an entry coefficient.",
        sum(_size(t[k]['codes'], 2) for k in ('join', 'triple')))
    p = 'r066/duration66.json'
    add(p, "Hold ceiling", "hold66.reserve returns a measured duration ceiling.",
        calibration=_size(data(p)['ceilingMs']))
    p = 'r066/ring66.json'
    t = data(p)
    _require(t['method'] == 'geometry', p)
    add(p, "Ring forecast", "hold66.windows uses the selected geometry logit in "
        "ring66.forecast with seven signed coefficients.", _size(t['q'], 7))
    p = 'r071/phrase70.json'
    add(p, "Returned phrase", "respond71.measured uses motif70.contrast on all 24 "
        "features. The edition inventory is descriptive.", _size(data(p)['weights'], 24))
    p = 'r071/recent71.json'
    add(p, "Recent activity", "chance71.sample uses this separate 20-weight forecast "
        "as the reference probability for the actual draw with and without the phrase "
        "contrast.", _size(data(p)['weights'], 20))
    p = 'r092/bite92.json'
    t = data(p)
    add(p, "Neighbor timing", "room92.reference and couple170 use the two intercepts "
        "of the selected mean log-gap regression in round092/fit92.py. The cap is a guard.",
        _size(t['log_ms'], 2), calibration=_size(t['capMs']))

    p = 'r110/pulse108.json'
    t = data(p)
    shapes = dict(D=(71, 16), U=(71, 64), V=(32, 16), W=(32, 64), b=(64,), c=(16,))
    _require(t['bits'] == 8 and set(t['weights']) == set(shapes), p)
    total = 0
    for name, dims in shapes.items():
        r = t['weights'][name]
        _require(tuple(r['shape']) == dims, p)
        def decode(k, dtype):
            return np.frombuffer(base64.b64decode(r[k], validate=True), dtype=dtype)
        if len(dims) == 2:
            codes = decode('codes', 'i1').reshape(dims)
            scales = decode('scales', '<f4')
            _require(codes.min() >= -127 and (scales > 0).all(), p)
            _size(scales, dims[1])
            total += codes.size
        else:
            total += _size(decode('raw', '<f4'), *dims)
    dormant = (shapes['D'][0] + shapes['V'][0] + 1) * (shapes['c'][0] - 11)
    add(p, "Recurrent pulse", "prefix110.predict → law98.one uses 71×16 + 71×64 + 32×16 "
        "+ 32×64 signed weights and 64 + 16 float biases. codec99.unpack also decodes "
        "160 omitted scales. voice12 → divide110.compare uses the 11 rhythm probabilities. "
        "The five auxiliary sigmoid outputs are computed and dropped, including "
        "5×(71 + 32 + 1) coefficients in D, V and c.", total, inactive=dormant)
    p = 'r113/activity112.py'
    add(p, "Passage activity", "round112/export112.py embeds 57 coefficients in A. "
        "passage113.mark uses activity112.probability to set the offer gain.",
        _size(_literal(root / p, 'A'), 57))
    p = 'r117/ring.json'
    add(p, "Key decay", "renew117.levels and later sustain checks use 51 measured sample "
        "lifetimes. The statistical trial supplied no predictive fit, per round117/README.md.",
        calibration=_size(list(data(p).values()), 51))
    p = 'r119/pulse118.json'
    total = 0
    for meter, period in [('3/4', 3), ('6/8', 2)]:
        for task, width in [('contact', 4), ('rhythm', 6)]:
            a = np.array(data(p)[meter][task])
            _require(np.max(abs(a.sum(axis=-1) - 65535)) <= 2 and a.min() >= 0, p)
            total += _size(a, period, width+1, width)
    add(p, "Dance pulse masses", "dance119.support, anticipate and line use round118/export118.py "
        "conditional probability tables. Five beats × (5×4 + 7×6). COLOR is editorial.",
        table=total)
    p = 'r120/cell_timing.json'
    timing = data(p)
    add(p, "Subdivision probabilities", "open120.cell uses the fitted p tables from "
        "instrument_practice/fit_cell_timing.py. Include stored masses before filtering "
        f"other and infeasible ratios across {len(timing)} contexts. Omit counts and support.",
        table=_mass([list(r['p'].values()) for r in timing.values()]))
    p = 'r120/passaggio_model.json'
    t = data(p)
    _require(not t['adapt'] and t['depth'] == 1, p)
    add(p, "Interval probabilities", "open120.path samples smoothed interval frequencies "
        "from instrument_practice/fit_passaggi.py, nine contexts × eight intervals.",
        table=_mass(t['weights'].values()))
    p = 'r169/bar169.json'
    t = data(p)
    add(p, "Previous bar adjustment", "bar169.adjustment uses two fitted log odds for "
        "3/4 contact and rhythm per round169/fit169.py. No 6/8 adjustment.",
        sum(_size(t[k]['3/4']) for k in ('contact', 'rhythm')))
    p = 'r174/pickup/rank.py'
    texture = _literal(root / p, 'TEXTURE')
    add(p, "Pickup renewal", "entrance.perform calls rating on a missed first beat. "
        "The embedded WEIGHTS contain 21 synthetic landing coefficients.",
        _size(_literal(root / p, 'WEIGHTS'), 21))
    add(p, "Pickup acoustic scores", "entrance → change.select → voice, arrival, pulse and "
        "motion.select → rank.order. Three eligible fits for line, lift and passing each "
        "use eight coefficients including bias.", sum(_size(texture[k]['coef'], 8)
        for k in ('line', 'lift', 'passing')))
    add(p, "Pickup pair control", "rank.order filters pair before sorting, even if its "
        f"{_size(texture['pair']['coef'], 8)} coefficients are evaluated.")
    add('r174/case.js', "Audio filter", "Playback filter settings do not participate in reader.chains.")
    add(manifest_path, "Checkpoint manifest", "Integrity metadata only.")
    p = 'playing/meter_weights.json'
    t = data(p)
    _require(t['variant'] == 'meter', p)
    add(p, "Written meter", "voice12 → division.offers → meter_fit.utility uses the meter "
        "variant's 33 coefficients. Carrier tuples with raw counts are observations.",
        _size(t['weights'], 33))
    p = 'playing/pairs172.json'
    t = data(p)
    _require(not any(t['tempo']), p)
    add(p, "Unequal pairs", "division uses shape172._fraction. The additive ratio fit has "
        "one level and four shrunken phase effects from inegal/fit.py. The three "
        "zeroed tempo entries are never used. The transfer scale is a measured median.",
        _size(t['ratio_level']) + _size(t['phase'], 4), calibration=_size(t['scale']))
    p = 'playing/shake.json'
    t = data(p)
    _require(t['level'] == 5, p)
    add(p, "Trill shape", "play.py → shake.offer → sample uses five coefficients and "
        "five duration interactions fitted by trill/fit.py. Five scale estimates shape "
        "the noise. The first residual deviation is unused.", _size(t['mu'], 10),
        calibration=_size(t['sd'], 6)-1)
    required = {s for s in scope if not s.endswith('.py')} | {manifest_path}
    _require(required <= {r['path'] for r in rows}, "Unclassified non-code asset")
    return rows
