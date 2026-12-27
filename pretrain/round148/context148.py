"""Inspect each changed section against its own performed R138 predecessor."""
import sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/'round139'),str(P/'round106')]
from listen139 import collapse,digest,verify,run
from sections106 import read

def collect(v):
    todo=[]
    for tag in ('dev','fresh','draw','off'):
        for a,b,d in zip(*(read(t,tag)for t in ('138','146','148')),strict=True):
            assert a[:2]==b[:2]==d[:2] and b[-1]['midi']==d[-1]['midi']
            if a[-1]['midi']==d[-1]['midi']:continue
            assert all(a[-1].get(name)==d[-1].get(name)for name in ('wanted','played','sounded'))
            k,c,m={'138':a,'146':b,'148':d}[v]
            todo.append((tag,k,c,m))
    spec=run.init(v)
    import reader,keyaudit
    rows=[]
    for tag,k,c,m in todo:
        p=reader.chains(**c)
        out=verify(p,c)
        assert out['midi']==m['midi']
        ns,clock,_=keyaudit.decode(reader.verified24(p))
        anchor,extra=collapse(ns,p['voicelines'],('remote139','landing141'))
        locations=[]
        for i,line in enumerate(p['voicelines']):
            offer=line.get('speaking',{})
            if not offer.get('landing141')and not offer.get('remote139'):continue
            roles=[e['kind']for e in p['cadential']['cadences']if e['arrival']==i]
            locations.append([i,roles,len(offer['contacts'])])
        rows.append(dict(panel=tag,id=k,config=digest(c),midi=m['midi'],clock=digest(clock),
                         keys=digest(sorted(ns)),left=digest([n for n in ns if n[3]!=2]),extra=extra,
                         without=anchor,at=locations,contacts=len(ns)))
    L.mkdir(exist_ok=True,parents=True)
    (L/f'ground-{v}.json').write_text(json.dumps(dict(archive=spec['after_sha256'],rows=rows)))
    print(v,[(r['id'][0],r['at'])for r in rows],flush=True)

def compare():
    def rows(v):
        d=json.loads((L/f'ground-{v}.json').read_bytes())
        assert d['archive']==json.loads((P/f'round{v}'/'candidate.json').read_bytes())['after_sha256']
        return d['rows']
    before,after=rows('138'),rows('148')
    assert after==rows('146')
    assert len(after)==5
    for x,y in zip(before,after,strict=True):
        assert all(x[k]==y[k]for k in ('panel','id','config','clock','left'))
        assert x['keys']==y['without'] and y['contacts']==x['contacts']+y['extra']
        assert y['extra']==sum(n for _,r,n in y['at'])>0
    return after
if __name__=='__main__':
    if sys.argv[1]=='check':print(sum(x['extra']for x in compare()))
    else:collect(sys.argv[1])
