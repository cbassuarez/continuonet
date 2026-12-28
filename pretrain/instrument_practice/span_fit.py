"""Fit an optional quick return separately from the time needed to complete one."""
from pathlib import Path
import json
import math
from collections import Counter
from hashlib import sha256
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import span_data as data
from opportunity import pulse
import numpy as np

SEED = 42017
LABELS = ['intercept','downbeat','on_pulse','compound','air','sarabande',
          'prelude','siciliene','log_quarters','log_planned_seconds']
STUDY = HERE/'span_result.json'


def features(host):
    m = host.meter
    beat = host.beat / pulse(m)
    title = host.movement.lower()
    return [1.,float(host.beat==0),float(abs(beat-round(beat))<1e-6),
            float(int(m.split('/')[0]) in (6,9,12)),
            *[float(x in title) for x in ('_air','_sarabande','_prelude','_siciliene')],
            math.log2(host.quarters),math.log2(.15+min(2.,host.planned)) if host.planned else 0.]


def completion(t):
    # Waiting time for two arrivals when the mean interval is 125 ms.
    t = 8*np.asarray(t)
    return -np.expm1(-t)-t*np.exp(-t)


def sigmoid(z):
    return np.exp(-np.logaddexp(0,-np.asarray(z)))


def weights(rows):
    counts = Counter(r.source for r in rows)
    out = np.array([1/counts[r.source] for r in rows])
    return out/out.sum()


def solve(rows,columns,prior=None,gate=False,shuffle=False):
    x = np.asarray([features(r) for r in rows])
    x[:,[j for j in range(x.shape[1]) if j not in columns]] = 0.
    y = np.array([r.return_seen for r in rows])
    m = weights(rows)
    if shuffle:
        np.random.default_rng(SEED).shuffle(y)
    mask = completion([r.planned for r in rows]) if gate else np.ones(len(y))
    base = np.zeros(x.shape[1]) if prior is None else np.array(prior)
    penalty = np.full(len(base),.001 if prior is None else .002)
    penalty[0] = 1e-7
    w = base.copy()
    for _ in range(32):
        q = sigmoid(x@w)
        p = mask*q
        adjust = (1-q)/(1-p)
        gradient = x.T@(m*(p-y)*adjust) + penalty*(w-base)
        fisher = (x.T*(m*p*(1-q)*adjust))@x + np.diag(penalty)
        step = np.linalg.solve(fisher,gradient)
        w -= step/max(1.,float(abs(step).max())/.8)
    assert np.isfinite(w).all()
    return w.tolist()


def learn(signs,train):
    assert {r.source for r in signs}==data.PRINT
    assert {r.source for r in train}=={'MIDI1','MIDI2','MIDI3'}
    assert not {r.movement for r in signs}&{r.movement for r in train}
    cols = {
        'constant':[0], 'context':list(range(8)), 'written':list(range(9)),
        'clock':[*range(8),9], 'joint':list(range(10)), 'exposure':[0],
        'choice':list(range(9)), 'scratch':list(range(9)),
        'shuffled':list(range(9)), 'no_context':[0,8],
    }
    fits = {}
    for label,active in cols.items():
        gate = label in ('exposure','choice','scratch','shuffled','no_context')
        pre = None if label in ('scratch','constant','exposure') else solve(
            signs,[j for j in active if j!=9])
        coef = solve(train,active,prior=pre,gate=gate,shuffle=label=='shuffled')
        fits[label] = dict(coef=coef,gate=gate,pre=pre)
    return fits


def predictions(rows,fits):
    x = np.asarray([features(r) for r in rows])
    mask = completion([r.planned for r in rows])
    return {k:sigmoid(x@np.asarray(model['coef']))*(mask if model['gate'] else 1.)
            for k,model in fits.items()}


def report(rows,fits):
    y = np.array([r.return_seen for r in rows])
    predictions_by_fit = predictions(rows,fits)
    def loss(q):
        assert np.isfinite(q).all() and (q>0).all() and (q<1).all()
        return round(float(np.mean(-np.log(np.where(y,q,1-q)))),7)
    losses = {k:loss(q) for k,q in predictions_by_fit.items()}
    others = {k:v for k,v in losses.items() if k!='choice'}
    return dict(n=len(rows),positives=int(sum(y)),loss=losses,
                choice_expected=round(float(predictions_by_fit['choice'].sum()),3),
                wins=losses['choice']<min(others.values()),rival=min(others,key=others.get))


def groups(rows,key,fits):
    names = sorted(set(key(r) for r in rows))
    return {n:report([r for r in rows if key(r)==n],fits) for n in names}


def evidence(rows):
    out = {}
    for group,part in [('all',rows),('marked',[r for r in rows if r.mark]),
                       ('unmarked',[r for r in rows if not r.mark])]:
        out[group] = dict(hosts=len(part),near=sum(r.return_seen for r in part),
                          farther=sum(r.other for r in part))
    return out


def simulate(fits):
    grid = [(1,.3),(1,.6),(1,1.2),(.5,.6),(2,.6)]
    result = []
    for d,seconds in grid:
        host = data.Host('model','probe',d,seconds,'4/4',0,0)
        values = {k:round(float(v[0]),7) for k,v in predictions([host],fits).items()}
        result.append(dict(quarters=d,planned=seconds,estimates=values))
    assert result[0]['estimates']['choice']<result[1]['estimates']['choice']<result[2]['estimates']['choice']
    assert math.isclose(completion(0.),0.)
    return result


def generate():
    data.verify()
    titles = data.scores()
    signs = data.printed(titles)
    midi, m_counts = data.keyboard()
    train = [r for r in midi if r.source in {'MIDI1','MIDI2','MIDI3'}]
    reserved = [r for r in midi if r.source in {'MIDI4','MIDI5'}]
    assert len(train)+len(reserved)==len(midi)
    fits = learn(signs,train)
    acoustic,counts = data.acoustic(titles)
    assert not {r.movement for r in signs}&{r.movement for r in acoustic}
    primary = [r for r in acoustic if r.source!='Schroeter']
    held = groups(reserved+acoustic,lambda r:r.source,fits)
    by_title = groups(acoustic,lambda r:r.source+'_'+r.movement,fits)
    screened = evidence(primary)
    a,b = screened['marked'],screened['unmarked']
    enrichment = a['near']*b['hosts']>b['near']*a['hosts']
    accepted = fits['choice']['coef'][8]>0 and enrichment and all(
        r['positives']>=5 and r['wins'] for s,r in held.items() if s!='Schroeter')
    hashes = {name:sha256((HERE/name).read_bytes()).hexdigest()
              for name in ('span_data.py','span_fit.py','span_plan.md','opportunity.py')}
    return dict(inputs=data.PINS,code=hashes,seed=SEED,features=LABELS,
                marks=dict(notes=len(signs),positive=sum(r.return_seen for r in signs),
                           movements=len({r.movement for r in signs})),
                models=fits,training=groups(train,lambda r:r.source,fits),
                midi_selection=m_counts,recording_selection=counts,
                evidence=screened,marked_enrichment=enrichment,
                evidence_by_source={source:evidence([r for r in acoustic if r.source==source])
                                    for source in sorted(set(r.source for r in acoustic))},
                held=held,movements=by_title,grid=simulate(fits),accepted=accepted)


if __name__=='__main__':
    result = generate()
    raw = json.dumps(result,indent=1,allow_nan=False,sort_keys=True)+'\n'
    if '--check' in sys.argv:
        assert STUDY.read_text()==raw
    else:
        STUDY.write_text(raw)
    stored = json.loads(STUDY.read_text())
    assert simulate(stored['models'])==stored['grid']
    print(stored['marks'],stored['evidence'],stored['accepted'])
    for k,v in stored['held'].items():
        print(k,v['n'],v['positives'],v['rival'],v['loss']['choice'],v['loss'][v['rival']])
