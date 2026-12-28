"""Reproduce the R165 ablation with one local extracted reader and NumPy."""
from pathlib import Path
from types import SimpleNamespace as Box
from collections import Counter
from itertools import permutations
from unittest.mock import patch
from contextlib import nullcontext
import argparse
import hashlib
import json
import os
import random
import sys

for name in ('VECLIB_MAXIMUM_THREADS', 'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS',
             'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
import numpy as np
from bank import bank, pilot

HERE = Path(__file__).resolve().parent
PIN = '87834deebbb4c594e68d986945915528cfd8982c3e327090bcd638accd15e560'
ARMS = ('stock', 'copy', 'zero')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def hash_json(obj):
    data = json.dumps(obj, default=lambda x:x.tolist(), sort_keys=True, allow_nan=False)
    return sha(data.encode())

def attach(root):
    global reader, play, keyaudit, reinforce, history
    manifest = json.loads((root/'r165/manifest.json').read_bytes())
    assert hash_json(manifest['files']) == manifest['sha256'] == PIN
    for name, digest in manifest['files'].items():
        assert sha((root/name).read_bytes()) == digest, name
    os.chdir(root)
    sys.path.insert(0, str(root))
    import reader, play, keyaudit, reinforce, history
    selected = play.selected()
    assert set(selected) == {'gesture','touch','strand','phrase'}
    with np.load('models/full.npz',allow_pickle=False) as full:
        assert all(np.array_equal(.5*full[k],w) for k,w in selected.items())
    return {k:manifest['files'][k] for k in ('models/reinforced.npz','models/full.npz',
        'models/motion.json','models/longform.json','models/touches.json','models/actions.json','reinforce.py')}

def observe(bass, notes):
    """Classify the final sounding right hand in each bass interval, including held keys."""
    labels = []
    for pitch, start, duration, *_ in bass:
        a = round(start*960)
        d = round(duration*960)
        window = [[m-pitch, (on-a)/d, min(1.,(off-a)/d),int(on<a)]
                  for on,off,m,track in notes if track==2 and on<a+d and off>a]
        labels.append(history.observe(window)[0])
    return np.asarray(labels)

def score(notes, count, passes, quarters, y):
    # Exactly the fields read by the bundled training objective.
    env = Box(n=count, cycles=passes, src={'length':quarters})
    reward = reinforce.reward(env, Box(notes=notes), y)
    assert np.isfinite(reward).all()
    assert abs(reward[0] - reward[1:] @ np.array([.18,.19,.23,.40])) < 1e-12
    return reward.tolist()

def check_pilot():
    native = play.run
    checks = []
    def compare(env, *args, **kwargs):
        kb,y,v,log = native(env,*args,**kwargs)
        direct = reinforce.reward(env,kb,y).tolist()
        actions = kb.actions()
        reconstructed = schedule(actions)
        assert direct == score(reconstructed,env.n,env.cycles,env.src['length'],y)
        ticks = sorted((n['a'],n['u'],n['m'],2 if a['hand']=='R' else 0)
                       for a,n in zip(actions,reconstructed,strict=True))
        assert np.array_equal(y,observe([(b['b'],b['on'],b['d']) for b in env.score],ticks))
        checks.append(dict(keys=len(kb.notes),reward=direct))
        return kb,y,v,log
    with patch.object(play,'run',compare):
        p = reader.chains(**pilot())
    assert checks
    final = measure(p,pilot())[0]
    return dict(internal=checks, final=final)

def schedule(actions):
    return [dict(a=round(n['on']*960),u=round(n['end']*960),m=n['m'],
                 event=n['event'],bass=n['bass']) for n in actions]

def measure(p,c):
    assert p['seed']==c['seed'] and p['round024']['model']=='R165' and p['history']=='played'
    raw = reader.verified24(p)
    notes,tempo,ppq = keyaudit.decode(raw)
    assert ppq == 960
    fingering = p['fingering']['assignments']
    assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in fingering) == notes
    active = schedule(p['actions'])
    assert sorted((n['a'],n['u'],n['m'],0 if n['bass'] else 1 if a['hand']=='L' else 2)
                  for n,a in zip(active,p['actions'],strict=True)) == notes
    passes = c['passes']
    n = len(c['text'].replace('|',' ').split())
    q = p['plans'][0]['end']
    assert len(p['trajectory']) == len(p['bass']) == n*passes
    assert len(p['plans'])==passes and all(s['start']==i*q and s['end']==(i+1)*q
                                           for i,s in enumerate(p['plans']))
    y = observe(p['bass'],notes)
    logged = np.array([r['observed'] for r in p['trajectory']])
    counts = np.bincount(y,minlength=24)
    proposals = [(r['profile'],r['strand'],r['action'],r['mode']) for r in p['trajectory']]
    fingerprints = dict(midi=sha(raw), notes=hash_json(notes), clock=hash_json(tempo),
        fingers=hash_json(fingering), registration=hash_json(p['registration']),
        bass=hash_json(p['bass']), actions=hash_json(p['actions']), proposals=hash_json(proposals),
        pitches=hash_json(sorted((a,m,t) for a,b,m,t in notes)),
        pitchCounts=hash_json(sorted((m,t) for a,b,m,t in notes)),
        attacks=hash_json(sorted((a,t) for a,b,m,t in notes)),
        releases=hash_json(sorted((b,t) for a,b,m,t in notes)))
    return dict(keys=len(notes), evidence=p['round024']['evidence'], **fingerprints,
                observed=y.tolist(), observed_mismatches=int(np.sum(y!=logged)),
                reward=score(active,n,passes,q,y),logged_reward=score(active,n,passes,q,logged),
                effective=reinforce.effective(counts)), Counter(notes)

def solve(c,arm):
    # Do not alter reader options, retry logic, later heuristics or exogenous draws.
    weights = play.blank() if arm=='zero' else {k:v.copy() for k,v in play.selected().items()}
    calls = 0
    def select():
        nonlocal calls
        calls += 1
        return weights
    with (nullcontext() if arm=='stock' else patch.object(play,'selected',select)):
        try:
            p = reader.chains(**c)
        except ValueError as e:
            return {'refusal':type(e).__name__+': '+str(e)[:250]},Counter(),calls
        assert arm=='stock' or calls>0
        return *measure(p,c),calls

def panel():
    rows = []
    orders = list(permutations(ARMS))
    for i,(family,c) in enumerate(bank()):
        order = orders[(i+i//6)%6]
        row = dict(family=family, request=c, order=order)
        rng = random.getstate(), np.random.get_state()
        result, notes, visits = {}, {}, {}
        for arm in order:
            random.setstate(rng[0])
            np.random.set_state(rng[1])
            result[arm],notes[arm],visits[arm] = solve(c,arm)
        assert result['stock'] == result['copy']
        row.update(stock=result['stock'],zero=result['zero'],copy_exact=True,selectors=visits)
        if 'refusal' not in row['stock'] and 'refusal' not in row['zero']:
            row['added']=sum((notes['stock']-notes['zero']).values())
            row['removed']=sum((notes['zero']-notes['stock']).values())
        rows.append(row)
        if len(rows)%6==0:
            print(family,len(rows),flush=True)
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player',type=Path,help='Extracted, unmodified R165 research player')
    parser.add_argument('--out',type=Path,default=HERE/'observations.json')
    args=parser.parse_args()
    out=args.out.resolve()
    files=attach(args.player.resolve())
    pilot_check=check_pilot()
    print('Pilot validated',flush=True)
    rows=panel()
    out.write_text(json.dumps(dict(checkpoint=PIN,components=files,numpy=np.__version__,
        python=sys.version.split()[0],pilot=pilot_check,bank_sha256=hash_json(list(bank())),
        rows=rows),allow_nan=False,sort_keys=True,indent=1)+'\n')
