"""Separate changes in the written strand, played bass and its extra keys."""
import sys
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json,gzip
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round119')]
from panel120 import requests,run,verify,save,L
from panel119 import examples
def exercises(v):
    if int(v)>=119:
        for k,c,w in requests():yield k,c
    for k,c in examples():yield k,c
def profile(p,c):
    import keyaudit,reader
    proof=verify(p,c)
    notes,tempos,_=keyaudit.decode(reader.verified24(p))
    def cuts(i):
        slot=p['structure'][i]
        return round(960*slot['t']),round(960*(slot['t']+slot['d']))
    lower=[sorted((a,b,m)for a,b,m,h in notes if h==j)for j in (0,1)]
    upper=sorted((a,b,m)for a,b,m,h in notes if h==2)
    def activity(i):
        lo,hi=cuts(i)
        return [(a-lo,b-lo,m)for a,b,m in upper if lo<=a<hi]
    slots=[]
    for i,line in enumerate(p['voicelines']):
        slots.append(dict(name=line.get('type'),events=activity(i),tag=sorted(k for k in line if k in (
            'open_passage','flow54','inside107','renew117','dance119','prefix110','passage113','speak','speak121','speak122'))))
    cads=[(item['kind'],item['approach'],item['arrival']) for item in p['cadential']['cadences']]
    return dict(principal=lower[0],added=lower[1],written=proof['signature'],midi=proof['midi'],floor=p['bass'],
        turns=len(proof['turns']),slots=slots,omit=p['round024']['omit'],allocation=p['round024']['allocation'],
        closes=cads,last=len(slots)-1,ticks=round(960*p['length']))
def file(v):return L/(v+'-hands.json.gz')
def capture(v):
    spec=run.init(v)
    import reader
    rows={}
    for k,c in exercises(v):
        p=reader.chains(**c)
        rows[k]=profile(p,c)
        if len(rows)%24==0:print(v,len(rows),flush=True)
    file(v).write_bytes(gzip.compress(json.dumps(dict(checkpoint=spec['checkpoint'],rows=rows)).encode(),mtime=0))
def read(v):
    z=json.loads(gzip.decompress(file(v).read_bytes()))
    assert z['checkpoint']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['checkpoint']
    return z['rows']
def summarize(before,after):
    x,y=map(read,(before,after))
    out={}
    for k,u in x.items():
        v=y[k]
        assert u['written']==v['written'] and u['floor']==v['floor'] and u['closes']==v['closes']
        label=k.split('-')[-1]if k.split('-')[-1] in ('air','passacaille','chaconne','sicilienne')else k.split('-')[0]
        stats=out.setdefault(label,Counter())
        stats.update(cases=1,changed=u['midi']!=v['midi'])
        for hand in ('principal','added'):
            a,b=u[hand],v[hand]
            stats[hand+'ReleaseOrAttack']+=a!=b
            stats[hand+'Attack']+=sorted((m,t)for t,end,m in a)!=sorted((m,t)for t,end,m in b)
            stats[hand+'Pitch']+=sorted(m for t,end,m in a)!=sorted(m for t,end,m in b)
        def count(z,i):return len(z['slots'][i]['events'])
        def late(z,i):return sum(a>=300 for a,b,m in z['slots'][i]['events'])
        for term,ids in (('final',[u['last']]),('earlierLand',[i for kind,a,i in u['closes']if i!=u['last']]),
                         ('approach',[a for kind,a,i in u['closes']if a is not None])):
            for i in ids:
                stats[term+'N']+=1
                stats[term+'Lost']+=late(v,i)<late(u,i)
                stats[term+'New']+=late(v,i)>late(u,i)
                stats[term+'Changed']+=v['slots'][i]['events']!=u['slots'][i]['events']
        for i in v['allocation']['removed']:
            stats['donated']+=1
            stats['hadMovement']+=late(u,i)>0
            stats['nearClose']+=any(i in (a,b)for _,a,b in u['closes'])
    return out
if __name__=='__main__':
    if len(sys.argv)==2:capture(sys.argv[1])
    else:
        a,b=sys.argv[1:]
        out=summarize(a,b)
        save(D.parent/('round'+b)/'hands.json',out)
        for k,r in out.items():print(k,{f:w for f,w in r.items()if w})
