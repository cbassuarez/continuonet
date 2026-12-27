"""Account for every changed slot, including the ones outside a listening window."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from listen139 import samples,run,read,verify,patterns,balance,measure,digest,L

def dry(keys,ms,start,stop,life):
    last=ms(start);pieces=[]
    for a,b,m in keys:
        if a>=stop or b<=start:continue
        if ms(a)>last:pieces.append(ms(a)-last)
        last=max(last,min(ms(b),ms(a)+life[m]))
    if last<ms(stop):pieces.append(ms(stop)-last)
    return [round(sum(pieces),2),round(max(pieces,default=0.),2)]

def observe(p,i,meter):
    import reader,keyaudit
    from r117 import renew117
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    def ms(t):return clock(t)/960000
    s=p['structure'][i]
    x,y=round(s['t']*960),round((s['t']+s['d'])*960)
    upper=[(a,b,m)for a,b,m,h in ns if h==2]
    window=[(a,b,m)for a,b,m in upper if x<=a<y]
    assert not any(m not in s['voicing'] for a,b,m in window)
    marks=[ms(x),*[ms(a) for a,b,m in window],ms(y)]
    degrees=s['degrees']
    order=[s['b']%12,degrees[3],degrees[5]if 5 in degrees else degrees[6]]
    assert set(order)==set(s['pcs'])
    # For a 6/3 read fifth as sixth, and root as written bass.
    support=balance(ns,lambda t:ms(t)/1000,x,y,order,meter)
    line=p['voicelines'][i]
    assert line['action']=='base'
    return dict(slot=i,role=s['role'],beats=s['d'],bar=p['time_signature'],grip=s['voicing'],
                seconds=round((ms(y)-ms(x))/1000,3),off=dry(upper,ms,x,y,renew117.levels()),
                attacks=patterns(window,ms,0),groups=patterns(window,ms,60),support=support,
                onsets=[[round(ms(t)-ms(x),2),m]for t,u,m in window],gap=round(max(b-a for a,b in zip(marks,marks[1:])),2))

def collect(v,trial,tags):
    spec=run.init(v)
    import reader
    meter=measure()
    groups={}
    for tag in tags:
        old=read('138',tag);now=read(trial,tag)
        for k,c,w in samples(tag):
            if not now[k].get('extra'):continue
            ident=digest(c)
            if ident in groups:continue
            p=reader.chains(**c)
            proof=verify(p,c)
            assert proof['midi']==(old if v=='138'else now)[k]['midi']
            slots=now[k]['changes']
            groups[ident]=dict(tag=tag,name=k,slots=[observe(p,i,meter)for i in slots])
    print(v,trial,len(groups),flush=True)
    run.write(L/f'{v}-reprises-{trial}.json.gz',dict(source=spec['after_sha256'],of=trial,rows=groups,tags=tags))

def compare(trial):
    def get(v):
        z=json.loads(gzip.decompress((L/f'{v}-reprises-{trial}.json.gz').read_bytes()))
        assert z['source']==json.loads((D.parent/f'round{v}'/'candidate.json').read_bytes())['after_sha256']
        return z
    a,b=get('138'),get(trial)
    assert a['tags']==b['tags'] and a['rows'].keys()==b['rows'].keys()
    expected={digest(c)for tag in b['tags']for r in [read(trial,tag)]for k,c,w in samples(tag)if r[k].get('extra')}
    assert expected==set(b['rows'])
    for ident,y in b['rows'].items():
        x=a['rows'][ident]
        for r,t in zip(x['slots'],y['slots'],strict=True):
            assert all(r[k]==t[k]for k in ('slot','role','beats','bar','grip','seconds'))
            yield y['tag'],y['name'],r,t
if __name__=='__main__':collect(*sys.argv[1:3],sys.argv[3:])
