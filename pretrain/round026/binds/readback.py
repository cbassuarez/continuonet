"""Check every saved MIDI pair and the full run accounting without another generation."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel26 import freeze
from trace26 import HERE,OUT,digest,keyaudit,save
import figures

LOCK='3315fbccb35cec9f36fd30778c29e102c11fe163a21c47b7e9570b2775c317b1'


def read(sha):
    path=OUT/(sha+'.mid')
    assert digest(path)==sha
    notes,clock,q=keyaudit.decode(path.read_bytes())
    assert keyaudit.scan(notes,clock,q)['passed'] and q==960
    return notes,clock


def compare(spec,r):
    (a,tempo),(b,new)=read(r['original']),read(r['result'])
    assert a!=b and tempo==new
    cfg=spec['cfg']
    s=figures.read(cfg['text'],cfg['key'],int(cfg['meter'][0]))['slots']
    first,last=s[-2:]
    t,u=round(first.t*960),round(last.t*960)
    assert first.b-1==last.b
    assert r['feedback'] and r['eligible']
    assert u==r['join'] and t==r['report'][0]['cut']
    fixed=lambda notes:[n for n in notes if n[0]<t or n[-1]!=2]
    assert fixed(a)==fixed(b) and len(fixed(b))==r['contacts']
    assert len(set(a)-set(b))==r['removed'] and len(set(b)-set(a))==r['added']
    assert any(x==u and m==last.b and h==0 for x,y,m,h in b)
    upper=lambda notes:[(x,y,m) for x,y,m,h in notes if h==2 and (m-last.b)%12==0 and x<u<y]
    assert not upper(a) and tuple(r['held']) in upper(b)
    witness=u+round(last.d*960/5)
    sounding={(m-last.b)%12 for x,y,m,h in b if x<=witness<y and h==2}
    assert sounding.intersection((3,4))=={4 if r['degree']=='V' else 3}
    assert all(any(x==after and p==m and h==2 for x,y,p,h in b)
               for m,before,after in r['report'][0]['shifted'])
    return ('delay' if r['report'][0]['shifted'] else
            'carried' if any(x<t<y for i,m,x,y in r['report'][0]['replayed']) else 'release')


def main():
    panel=json.loads((HERE/'frozen.json').read_bytes())
    assert panel==freeze() and digest(HERE/'frozen.json')==LOCK
    report={}
    for name in ('development','controls','new'):
        path=HERE/(name+'.json')
        data=json.loads(path.read_bytes())
        assert data['frozen']==LOCK
        counts=Counter()
        seeds=Counter()
        signatures=set()
        for spec,r in zip(panel[name],data['results'],strict=True):
            assert spec['name']==r['name'] and spec['cfg']['seed']==r['seed'] and spec['degree']==r['degree']
            counts['requests']+=1
            if not r['changed']:
                assert r['original']==r['result'] and not r['eligible']
                counts['unchanged']+=1
                continue
            kind=compare(spec,r)
            counts[kind]+=1
            counts['pinned']+=r['contacts']
            counts['exchanges']+=r['exchanges']
            seeds[r['seed']]+=1
            signatures.add((r['name'],r['seed']))
        report[name]=dict(hash=digest(path),groups=len(signatures),draws=seeds,counts=counts)
    save(HERE/'readback.json',report)
    print(report)


if __name__=='__main__':
    main()
