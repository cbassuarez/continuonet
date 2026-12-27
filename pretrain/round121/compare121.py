"""Count returned pitches, repeated joins, surviving sections and attacks."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round113')]
from returns121 import exercises,fingerprint,save
import capture113,sections106
def folder(v):return D.parent/('round'+v)
def read(v,name):return json.loads((folder(v)/(name+'.json')).read_bytes())
def streams(v):
    def load(mode):
        data=json.loads(gzip.decompress((D.parents[1]/'local'/('round'+v)/f'returns-{mode}.json.gz').read_bytes()))
        assert data['checkpoint']==read(v,'candidate')['checkpoint']
        assert data['inputs']==fingerprint(list(exercises()))
        return data['data']
    a,b=map(load,('with','without'))
    assert a==load('replay')
    total=Counter();cases={}
    for tag,row in a.items():
        item=b[tag]
        assert 'fail'not in row and 'fail'not in item and 'failMulti'not in row and 'failMulti'not in item
        r,s=row['stream'],item['stream']
        assert len(r)==len(s)==4 and r[0]==s[0]
        distinct=lambda pool:len({u['right']for u in pool})
        same=0
        matches=[]
        for i,(x,y)in enumerate(zip(r,s,strict=True)):
            assert x['early']==y['early']==i and x['width']==y['width']and x['principal']==y['principal']
            assert x['allocation']==y['allocation'] and not y['answer']
            assert not x['allocation']['added'] and not x['allocation']['removed']
            if same==i and x['right']!=y['right']:
                assert x['answer']or x['history']!=y['history']
            same+=x==y
            matches.extend(x['answer'])
            total.update(contacts=x['notes'],stages=1,marks=len(x['marked']),audible=x['right']!=y['right'])
        total.update(passes=1,changed=same<4,fromUnique=distinct(s),toUnique=distinct(r),
            answers=len(matches),pitch=sum(int(x[1])for x in matches))
        if 'multi'in row:
            total.update(multiple=1,multiChanged=row['multi']['right']!=item['multi']['right'])
        cases[tag]=dict(before=distinct(s),now=distinct(r),observed=len(matches),
            heard=[x['right'] for x in r],actual=[x['answer']for x in r])
    return dict(checkpoint=read(v,'candidate')['checkpoint'],total=total,examples=cases)
def play(v):
    by={}
    for k in ('dev','fresh','draw','off'):
        out=Counter()
        for tag,c,p in sections106.read(v,k):
            out['calls']+=1
            if 'failed'in p or 'error'in p:out['failed']+=1;continue
            out['offered']+=bool(p.get('wanted'))
            out['played']+=bool(p.get('played'))
            out['seam']+=bool(p.get('sounded'))
        by[k]=out
    div={}
    for k in ('selected','conditioned','new','levels'):
        rows=capture113.load(v,k)
        div[k]=dict(n=len(rows),failed=sum('error'in z for z in rows),pairs=sum(z.get('span',0)>=2 for z in rows),
            longer=sum(z.get('span',0)>=3 for z in rows),allLines=sum(len(z.get('lines',[]))for z in rows))
    return dict(checkpoint=read(v,'candidate')['checkpoint'],sections=by,divisions=div)
if __name__=='__main__':
    for v in sys.argv[1:]:
        z=play(v);print(v,z['sections'],z['divisions'],flush=True)
        save(folder(v)/'sections.json',z)
        if (D.parents[1]/'local'/('round'+v)/'returns-replay.json.gz').exists():
            r=streams(v);print(v,r['total'])
            save(folder(v)/'returns.json',r)
