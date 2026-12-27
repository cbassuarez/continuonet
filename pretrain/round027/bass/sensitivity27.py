"""Post-plan sensitivity to legacy edition exposure, tiny collections and missing neighbors."""
from collections import defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import learn27 as fit27
import numpy as np


def directions(rows,train,refit=False):
    old = json.loads((HERE/'weights.json').read_bytes())['models']
    if refit:
        old = {k:fit27.train(train,subset=k) for k in ('joint','bass','upper')}
    names, x = fit27.matrix(rows,old,True)
    z = [x[:,names.index(n)] for n in ('joint','bass','upper','lower_live')]
    names = ['joint','bass','upper','lower_live']
    xx = fit27.fit.vector(rows)
    for key,kind in [('clean','full'),('clean_clock','clock')]:
        w = fit27.fit.fit(train,kind)
        p = fit27.fit.predict(xx,w)
        z.append(np.log(p[:,1]))
        names.append(key)
    return names,np.array(z).T


def describe(rows,names,z):
    by = defaultdict(lambda:defaultdict(list))
    for i,plain in fit27.contrasts(rows,mordent=True,strict=True):
        r = rows[i]
        by[r['source']][r['group']].append(fit27.metrics(z[i]-z[plain]).mean(axis=0))
    groups = {g:np.mean(v,axis=0) for a in by.values() for g,v in a.items()}
    sources = {s:np.mean([groups[g] for g in v],axis=0) for s,v in by.items()}
    if not groups:
        return dict(compared_marks=0)
    out = dict(groups={g:len(v) for a in by.values() for g,v in a.items()},
               by_source=fit27.report(names,np.mean(list(sources.values()),axis=0)),
               by_group=fit27.report(names,np.mean(list(groups.values()),axis=0)),
               source_scores={src:fit27.report(names,a) for src,a in sources.items()})
    out['compared_marks']=sum(out['groups'].values())
    out['leave_one_source_accuracy'] = {
        name:{src:round(float(np.mean([a[i,0] for s,a in sources.items() if s!=src])),6)
              for src in sources} for i,name in enumerate(names) if len(sources)>1}
    return out


def main():
    records = fit27.load()
    train = [r for r in records if r['fold']=='train']
    held = [r for r in records if r['fold']=='test']
    names,z = directions(held,train)
    known = [i for i,r in enumerate(held) if None not in (r['x']['prev'],r['x']['nxt'])]
    out = dict(strict=describe(held,names,z),both_neighbors=describe([held[i] for i in known],names,z[known]))
    # R026 rejected arrangement titles, but two retained composer fields say 'arr.'.
    tr = [r for r in train if r['group']!='BWV906']
    te = [r for r in held if r['group']!='BWV549']
    labels,z = directions(te,tr,refit=True)
    out['without_arrangements'] = describe(te,labels,z)
    matched = [i for i,r in enumerate(te) if all(r['x'][k] is not None and 35<=r['x'][k]<=64
               for k in ('prev','bass','nxt'))]
    out['within_range'] = describe([te[i] for i in matched],labels,z[matched])
    for name,r in out.items():
        print(name,r['compared_marks'],r.get('groups'),{k:v['accuracy'] for k,v in r.get('by_group',{}).items()})
    (HERE/'sensitivity.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
