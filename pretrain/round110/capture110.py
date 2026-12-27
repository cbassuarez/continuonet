"""Counterfactual votes on live candidates, followed by the unchanged physical and MIDI audits."""
import sys,json,gzip,time
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/'local'/HERE.name
sys.path[:0]=[str(HERE.parent/k)for k in ('round108','round104','round095')]
from cross95 import cases,run,pan
from panel104 import verify
from grounds103 import cases as grounds
from precision108 import choice
def jobs(panel):
    if panel=='common':
        return {k:c for k,c in cases()if c['style']=='air'}
    if panel=='fresh':
        return {f'{i}-{k[0]}-{k[2]}':dict(c,seed=c['seed']+80000)
                for i,(k,c)in enumerate(grounds(28,30))}
    raise KeyError(panel)

def audit(c):
    import reader,keyaudit
    from r110 import pulse98 as pulse
    p=reader.chains(**c)
    verify(p,c)
    ns,tempo,ppq=keyaudit.decode(reader.verified24(p))
    sound=[(a,b,m)for a,b,m,h in ns if h==2]
    clock=keyaudit.clock(tempo)
    votes=[]
    for i,r in enumerate(p['voicelines']):
        z=r.get('meter110')
        if z is None:continue
        x,w=z['start'],z['width']
        landed=r.get('type')=='diminution'
        heard=pulse.hear(sound,x,w,.060*w*960000000/(clock(x+w)-clock(x)))[0]
        votes.append(dict(**z,heard=heard,i=i,keys=r.get('keys'),landed=landed,rank=r.get('rank')))
    trace=p['round024']
    cad=[]
    for row in p['cadential']['cadences']:
        i=row['arrival']
        start,end=[round(p['structure'][j]['t']*960) for j in (row['approach'],i)]
        stop=end+round(p['structure'][i]['d']*960)
        cad.append(dict(kind=row['kind'],i=i,span=[start,stop],
              notes=[(a,b,m,h)for a,b,m,h in ns if start<=a<stop],
              bass=p['structure'][i]['b'],pcs=p['structure'][i]['pcs']))
    return dict(sha=trace['sha256'],physical=pan.fp(p['fingering']['assignments']),clock=pan.fp(tempo),
        n=len(ns),divisions=sum(r.get('type')=='diminution'for r in p['voicelines']),notes=ns,
        voices=[s['voicing']for s in p['structure']],cadence=cad,tests=votes,
        tonus=p['key'],meter=c['meter'],seed=c['seed'],turns=len(trace.get('bass104',[])),
        sections=trace.get('variation106',[]))

class Shadow:
    def __init__(self,reference):
        from r110 import divide110 as div,prefix110 as prefix
        self.vote=div.compare
        self.first=prefix.predict
        self.v=reference
        self.log=Counter()
        self.runtime=[]
    def predict(self,sig,period,cells,current,trim):
        from r110 import prefix110 as prefix
        from r110 import pulse98 as pulse,law98 as law
        t0=time.perf_counter_ns()
        y=self.first(sig,period,cells,current,trim)
        self.runtime.append(time.perf_counter_ns()-t0)
        with patch.object(prefix,'weights',lambda:self.v):
            original=self.first(sig,period,cells,current,trim)
        self.log['top']+=int(original[:11].argmax()!=y[:11].argmax())
        i=len(cells)+period*int(trim)
        v=prefix.weights()
        def predict(position,hist):
            x=pulse.slot(*sig,position,current)+pulse.context(period,hist)
            out,h=law.one(np.array(x,'f'),np.zeros(v['W'].shape[0],'f'),v)
            return law.probabilities(out)
        self.shadow=dict(float32=original,reset=predict(i,[a for l,a in cells]),empty=predict(i,[]))
        self.shadow['displaced']=self.first(sig,period,[([0]*12,[0]*6)]+cells,current,trim)
        return y
    def compare(self,y,choices,idx,k,draw):
        pick=self.vote(y,choices,idx,k,draw)
        self.log['tried']+=1
        self.log['changed']+=int(pick!=idx)
        for b,probs in self.shadow.items():
            self.log[b]+=int(self.vote(probs,choices,idx,k,draw)!=pick)
        return pick

def path(ver,panel,mode):
    return LAB/(ver+'-'+panel+'-'+mode+'.json.gz')
def load(v,panel,mode):
    doc=json.loads(gzip.decompress(path(v,panel,mode).read_bytes()))
    assert doc['source']==json.loads((HERE.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    return doc['rows']
def capture(ver,panel,mode):
    project=jobs(panel)
    fp=choice()[1]if mode!='old'else None
    s=run.init(ver)
    if mode=='old':
        player=LAB/json.loads((HERE/'candidate.json').read_bytes())['source']
        sys.path.append(str(player))
    from r110 import divide110 as div,prefix110 as prefix
    rows={};summary=Counter()
    with ExitStack()as stack:
        if mode=='float':stack.enter_context(patch.object(prefix,'weights',lambda:fp))
        if mode=='old'and panel=='common':
            current=load('110',panel,'byte')
            before=json.loads(gzip.decompress((LAB.parent/'round109/details.json.gz').read_bytes()))
            standard={r['case']:r['sha']for r in before['records']}
            assert s['after_sha256']==before['source']
        for ident,c in project.items():
            if mode=='old'and panel=='common'and standard[ident]==current[ident]['sha']:continue
            if mode=='byte':
                spy=Shadow(fp)
                with patch.object(prefix,'predict',spy.predict),patch.object(div,'compare',spy.compare):
                    data=audit(c)
                data.update(shadow=spy.log,us=[round(i/1000)for i in spy.runtime])
                summary.update(spy.log)
            else:data=audit(c)
            rows[ident]=data
            n=summary['readings']=len(rows)
            summary['ranked']+=len(data['tests'])
            summary['selected']+=sum(t['was']!=t['now']and t['landed']and 'withdrawn'not in t for t in data['tests'])
            if n<3 or n%16==0:print(n,summary,flush=True)
    run.write(path(ver,panel,mode),dict(source=s['after_sha256'],design=pan.fp(project),rows=rows))
    print('done',summary)
if __name__=='__main__':capture(*sys.argv[1:])
