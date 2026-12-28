"""Reader-level witness for a complete arpeggiando and all silent opportunities."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round159')]
from space159 import roles,run,digest,read,samples,verify

def sources(tag):
    return [(n,c)for n,c,m in samples(tag)]
def snapshot(p):
    import keyaudit,reader
    notes,tempo,_=keyaudit.decode(reader.verified24(p))
    clk=keyaudit.clock(tempo)
    assignments=p['fingering']['assignments']
    hand={(x['tick'],x['pitch']):x for x in assignments if x['track']==2}
    inside=set()
    out=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        f=v.get('flow54')
        if not f:continue
        t,u=round(s['t']*960),round((s['t']+s['d'])*960)
        mpb=clk(t+1)-clk(t)
        assert clk(u)-clk(t)==mpb*(u-t)
        ns=[z for z in notes if z[0]<u and z[1]>t]
        rh=[hand[a,m]for a,b,m,h in ns if a>=t and h==2]
        assert len(rh)==len(f['times'])+len(f['extra62'])
        inside.update((x['tick'],x['pitch'])for x in rh)
        out.append(dict(i=i,s=s['event'],a=t,b=u,bass=s['b'],roles=roles(s),mpb=mpb,
                   keys=rh,all=ns,grip=s['voicing'],flow=f))
    stamp=p['round024'].get('performance54',{})
    roll=stamp.get('roll')or{}
    body=p['round024'].get('join29',{}).get('after',{}).get('body',{})
    return dict(seed=p['seed'],mode=roll.get('mode'),wanted=(stamp.get('wanted_roll')or{}).get('mode'),
        clock=digest(tempo),count=len(notes),architecture=digest([p[k] for k in ('bass','structure','registration')]),
        lower=digest([n for n in notes if n[-1]!=2]),exit=digest(stamp.get('ending')),
        outer=digest([r for k,r in sorted(hand.items())if k not in inside]),
        outerNotes=digest([n for n in notes if n[-1]==2 and (n[0],n[2])not in inside]),
        flow=roll,joins=bool(body),attempts=stamp.get('attempts',()),slots=out)

def path(v,tag):return L/f'{v}-{tag}.json.gz'
def capture(v,tag='first',source=sources):
    cases=source(tag)
    if v=='161' and source is sources:recorded=read(v,tag)
    spec=run.init(v)
    import reader
    rows={}
    for n,c in cases:
        try:p=reader.chains(**c)
        except ValueError as exc:
            rows[n]=dict(failed=str(exc)[:120])
        else:
            m=verify(p,c)['midi']
            rows[n]=dict(snapshot(p),midi=m)
            if v=='161' and source is sources:assert m==recorded[n]['midi']
        if len(rows)%24==0:print(v,tag,len(rows),flush=True)
    assert len(rows)==len(cases)
    L.mkdir(exist_ok=True,parents=True)
    run.write(path(v,tag),dict(archive=spec['after_sha256'],inputs=digest(cases),rows=rows))

def load(v='161',tag='first',source=sources):
    data=json.loads(gzip.decompress(path(v,tag).read_bytes()))
    assert data['archive']==json.loads((P/f'round{v}/candidate.json').read_bytes())['after_sha256']
    assert data['inputs']==digest(source(tag))and set(data['rows'])=={k for k,c in source(tag)}
    return data['rows']
if __name__=='__main__':capture(*sys.argv[1:])
