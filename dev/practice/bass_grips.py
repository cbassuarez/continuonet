"""Inspect the issued paired reader's grip graph, leaving all decisions untouched.

.venv/bin/python -IB dev/practice/bass_grips.py
"""
from hashlib import sha256
from itertools import product
import json
from math import log, prod
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'local/instrument_practice'
OUT = LOCAL/'balance/register/grips.json'
RESOURCES = '87fa40fc3c2efcc706b55182e6f33698279e3058cad8118235fd4f5e22c97147'
HIGH = (62,65,69)
LOW = (57,62,65)
sys.path.insert(0,str(HERE))


def mount():
    for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
        os.environ[k] = '1'
    for k in list(os.environ):
        if k.startswith('CONTINUONET_') and k != 'CONTINUONET_SITE':
            del os.environ[k]
    flags = dict(ROUND=120, SPEAK=2, ENTRANCE=2, BOW_RHYTHM=1, SLUR=1, FIGURE=1,
                 INSIDE=1, SECOND=1, UNISSON=1, HANDOFF=1, SUSTAIN=2, PLACEMENT=1,
                 BOW_BARS=1, STRAIN_PLACEMENT=1, BALANCE=1, PAIRED=1)
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k] = str(v)
    import preview, form_test
    files,meta = preview.snapshot()
    assets = {k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'}
    assert sha256(json.dumps(assets,sort_keys=True,separators=(',',':')).encode()).hexdigest() == RESOURCES
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        return form_test.bridge(), meta


def issued(api,label,digest):
    import play, reader, keyaudit, substitution15
    runs, results = [], []
    run, chains = play.run, reader.chains
    def hands(env,*args,**kw):
        result = run(env,*args,**kw)
        runs.append((env,result[0].witness['assignments']))
        return result
    def capture(*args,**kw):
        p = chains(*args,**kw)
        results.append(p)
        return p
    c = json.loads((LOCAL/'handoff/listen/8855'/f'{label}.json').read_bytes())['config']
    with patch.object(reader,'chains',capture), patch.object(play,'run',hands):
        r = json.loads(api['realize'](json.dumps(c)))
    p = results[-1]
    raw = reader.verified24(p)
    assert sha256(raw).hexdigest() == digest == r['sha256'] and r['seed'] == c['seed']
    decoded = keyaudit.decode(raw)
    assert decoded[2]==960 and keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    env = next(e for e,a in reversed(runs) if a==p['fingering']['assignments'])
    assert env.path == [s['voicing'] for s in p['structure']]
    assert all(s.b==50 and s.text=='_' and not s.part for s in env.sl[:5])
    assert env.path[:5] == [LOW]*5 and env.path[5:7]==[(60,64,67),(62,65,70)]
    assert all(layer==(LOW,HIGH) for layer in env.graph[0][:5])
    return env,decoded,dict(midi=digest,contacts=len(r['notes']),
                            prior=[v.get('prior') for v in p['voicelines'][:7]])


def route(e, prefix):
    """Mass from the start through the same B-flat, with full suffix obligations."""
    import decisions, play
    layers, edges, initial = e.graph
    path = list(prefix) + e.path[len(prefix):]
    index = [layer.index(g) for g,layer in zip(path[:7],layers)]
    weights = [float(initial[index[0]])]
    constraints = []
    for i,(j,k) in enumerate(zip(index,index[1:])):
        weights.append(float(edges[i][j,k]))
        constraints.append(decisions.constraint(e.sl[i],e.sl[i+1],path[i],path[i+1],e.sl[i+2]))
    enter,leave,carry,cp = play.protect(e.sl,path)
    changes = {key:[i for i in range(len(path)) if held[i]!=getattr(e,key)[i]]
               for key,held in (('enter',enter),('leave',leave),('carry',carry))}
    missing = [row for row in cp['required_motion'] if row[-1] is None]
    legal = not (cp['parallels'] or cp['unprepared'] or missing or any(changes.values()))
    return dict(grips=path[:7], weights=weights, mass=prod(weights), nats=-log(prod(weights)),
                constraints=constraints, parallels=cp['parallels'], missing=missing,
                unprepared=cp['unprepared'], dutyChanges=changes, legal=legal)


def block_test(e,raw,path,ms):
    """Synthetic mechanical stress only. Tie common keys, lift only departing keys.

    Retain the issued LH and tempo through B-flat's first figure. No altered
    performance is encoded. These unornamented holds are independent of the
    reader's actual attack and release decisions.
    """
    import substitution15, keyaudit
    notes,tempo,ppq = raw
    start = [round(s.t*ppq) for s in e.sl[:8]]
    test = [n for n in notes if n[3]!=2 and n[0]<start[-1]]
    elapsed = keyaudit.clock(tempo)
    for m in sorted(set().union(*map(set,path))):
        at = None
        for i,grip in enumerate(path):
            if m not in grip:
                continue
            if at is None:
                at = start[i]
            if i+1<len(path) and m in path[i+1]:
                continue
            end = start[i+1]
            up = end
            if i+1<len(path):
                while elapsed(end)-elapsed(up)<ms*ppq*1000:
                    up -= 1
            test.append((at,up,m,2))
            at = None
    test.sort()
    hand = substitution15.solve(test,tempo,ppq)
    if hand['passed']:
        assert substitution15.verify(test,tempo,ppq,hand['assignments'])
    return dict(liftMs=ms, passed=hand['passed'], failures=hand['failures'],
                right=[r for r in hand['assignments'] if r['hand']=='R'])


def main():
    assert __debug__
    api,meta = mount()
    saved = json.loads((LOCAL/'balance/cb08837e124b/hands.json').read_bytes())
    controls = {r['name']:r['new'] for r in saved['checks']}
    readings, graphs = {}, []
    for level in (0,25,50,75,100):
        label = f'pedal-{level}'
        e,raw,readings[label] = issued(api,label,controls[label])
        rows,edges,initial = e.graph
        graphs.append((rows[:7],[w.tolist() for w in edges[:6]],initial.tolist()))
    assert all(g==graphs[-1] for g in graphs)
    original,returning,all_high = [route(e,(HIGH,)*n) for n in (0,4,5)]
    assert original['legal'] and returning['legal'] and not all_high['legal']
    fixed = [route(e,g) for g in product(*e.graph[0][:5])]
    possible = sorted([v for v in fixed if v['legal']],key=lambda x:x['nats'])
    exits = [route(e,(HIGH,)*5+(g,)) for g in e.graph[0][5]]
    for row in [original,returning,*exits]:
        row['samePitchClasses'] = sorted(m%12 for m in row['grips'][5]) == sorted(m%12 for m in e.path[5])
        row['relativeMass'] = row['mass']/original['mass']
        row['extraNats'] = row['nats']-original['nats']
        row['syntheticBlocks'] = [block_test(e,raw,row['grips'],ms) for ms in (0,55,88)]
    report = dict(session=meta['session'], checkpoint=meta['checkpoint'], resources=RESOURCES,
                  originalReadings=readings, layers=graphs[-1][0], edges=graphs[-1][1],
                  initial=graphs[-1][2], original=original, returnOnLastD=returning,
                  allHighWithEveryC=exits, fixedExit=dict(routes=len(fixed),legal=len(possible),
                  originalRank=1+next(i for i,x in enumerate(possible) if x['grips']==original['grips']),
                  returnRank=1+next(i for i,x in enumerate(possible) if x['grips']==returning['grips'])),
                  scope='Graph products include initial and six edges. Synthetic holds use the Florid clock and left hand only.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(meta['session'],report['fixedExit'])
    for row in [original,returning,*exits]:
        print(row['grips'][4:6],round(row['nats'],5),row['legal'],row['parallels'],
              [r['passed'] for r in row['syntheticBlocks']])


if __name__=='__main__':
    main()
