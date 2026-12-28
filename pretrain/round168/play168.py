"""Reproduce a native or continued request with the actual local Play bridge."""
import sys,json,os,gzip
from pathlib import Path
from collections import Counter
from hashlib import sha256
from unittest.mock import patch
D=Path(__file__).resolve().parent
P=D.parent
ROOT=P.parent
L=ROOT/'local'/D.name
SOURCE=ROOT/'local/round166/chaconne-8845.json'
sys.path[:0]=[str(D),str(P/'round163'),str(ROOT/'dev')]
from capture163 import run
import sequence
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
def mount(v='165',staged=False):
    L.mkdir(exist_ok=True)
    if staged:
        from stage168 import overlay
        spec=overlay(v,run,L)
    else:
        spec=run.init(v)
    source=sequence.bridge((SITE/'bridge.py').read_bytes())
    env={}
    exec(compile(source,'bridge.py','exec'),env)
    return spec,env['realize']
def play(fn,cfg):
    import reader
    out=[]
    old=reader.chains
    def wrapped(**kwargs):
        p=old(**kwargs)
        out.append(p)
        return p
    with patch.object(reader,'chains',wrapped):
        r=json.loads(fn(json.dumps(cfg)))
    if 'error'in r:return r,None
    p=out[-1]
    assert sha256(reader.verified24(p)).hexdigest()==r['sha256']
    return r,p

def compact(r,p,i=3):
    import reader,keyaudit
    # Sounding and freshly struck keys spanning the figure.
    if p is None:return r
    a,b,*_=r['bass'][i:i+2]+[r['length']]
    d=p['structure'][i]
    assert d['event']==i
    v=p['voicelines'][i]
    hand=p['fingering']['assignments']
    rows=[(round(1000*(s-a)),round(1000*(t-a)),m,h['hand'],h['kind'],h['i'])for (m,s,t,_),h in zip(r['notes'],p['actions'],strict=True)if s<b and t>a]
    return dict(seed=r['seed'],grip=d['voicing'],pcs=d['pcs'],role=d['role'],kind=v.get('type'),action=v.get('action'),prior=v.get('prior'),at=round(a,4),length=round(1000*(b-a)),rows=rows,midi=r['sha256'],ending=p['round024']['cadences'][-1:]if isinstance(p['round024']['cadences'],list)else None)

def trial(c0,fn,seeds):
    history=None
    for i,seed in enumerate(seeds):
        c=dict(c0,seed=seed,continuation=dict(after=history,keep=8))
        r,p=play(fn,c)
        if p is None:
            yield dict(stage=i,requested=seed,**r)
            continue
        history=r['join29']['after']
        yield dict(stage=i,requested=seed,**compact(r,p))

def main():
    spec,fn=mount()
    original=json.loads(SOURCE.read_bytes())
    c=original['jobs'][0]
    groups=dict(studio=[531607+q*7919 for q in range(8)],**{f'group{k}':range(1370000+8*k,1370008+8*k)for k in range(10)})
    for name,seeds in groups.items():
        data=list(trial(c,fn,seeds))
        (L/(name+'.json')).write_text(json.dumps(data,indent=1))
        print(name,len(data),Counter(str(d.get('grip'))for d in data),flush=True)
if __name__=='__main__':main()
