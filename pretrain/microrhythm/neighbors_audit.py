"""Apply the frozen predictor to all matching windows including possible continuations.

In particular do not discard a window because a flanking note repeats its
unknown central neighbor. Such conditioning could reveal the answer.
"""
from collections import defaultdict
import json
import numpy as np
from neighbors_fit import OUT,features,split,save,point,linked,weights,midi,sha


def all_windows():
    from neighbors_fit import WORK
    parts=json.loads((WORK/'signs20/signs.json').read_text())
    for track in parts:
        group=track['group']
        fold=split(group)
        if fold not in ('test','keyboard') or track['name'].startswith('08_huitieme_'):continue
        voices=defaultdict(list)
        for r in track['rows']:voices[r['voice']].append(r)
        for voice in voices.values():
            for i,(a,b,c) in enumerate(zip(voice,voice[1:],voice[2:])):
                if not linked(a,b) or not linked(b,c):continue
                host=point(a)
                if point(c)!=host or abs(point(b)-host) not in [1,2]:continue
                if max(a['holds'][0],b['holds'][0])>.500001:continue
                if any(x['gkeys'] or x['akeys'] for x in (a,b,c)):continue
                before=point(voice[i-1]) if i and linked(voice[i-1],a) else None
                after=point(voice[i+3]) if i+3<len(voice) and linked(c,voice[i+3]) else None
                # Duration-only isolation never looks at the flanking pitches.
                isolated=(before is None or voice[i-1]['holds'][0]>.500001) and c['holds'][0]>.500001
                yield dict(group=group,split=fold,host=host,bass=a['bass'],before=before,after=after,
                           up=int(point(b)>host),stable=a['bass']==b['bass']==c['bass']!=None,isolated=isolated)


def check(rows,fit,prior):
    if not rows:return {'n':0}
    def simple(row):
        m=row['host']
        for f in ['after','before']:
            note=row[f]
            if note is not None and abs(note-m) in (1,2):return .8 if m>note else .2
        return prior
    x=np.array([features(r['host'],r['bass'],r['before'],r['after']) for r in rows])
    y=np.array([r['up'] for r in rows])
    w=weights(rows)/len(rows)
    def score(p):
        return dict(loss=float(-w@(y*np.log(p)+(1-y)*np.log(1-p))),accuracy=float(w@(y==(p>.5))))
    return dict(n=len(rows),model=score(1/(1+np.exp(-x@fit))),
                frequency=score(prior),avoid_step=score(np.asarray([simple(r) for r in rows])))


if __name__=='__main__':
    fit=json.loads((OUT/'neighbors.json').read_text())
    scores=json.loads((OUT/'scores.json').read_text())
    assert scores['sha256']['local/rhythm/micro-03/neighbors.json']==sha(OUT/'neighbors.json')
    prior=scores['return']['prior']
    audit={}
    rows=list(all_windows())
    for fold in ['test','keyboard']:
        data=[r for r in rows if r['split']==fold]
        for label in ['all','stable','isolated']:
            audit[fold+'_'+label]=check([r for r in data if label=='all' or r[label]],fit['return'],prior)
    audit['all_midi']=check(list(midi()),fit['return'],prior)
    save(OUT/'sensitivity.json',audit)
    for k,v in audit.items():
        print(k,v['n'],[(name,round(z['loss'],3),round(z['accuracy'],3)) for name,z in v.items() if name!='n'])
