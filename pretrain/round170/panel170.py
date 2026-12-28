"""Independent complete readings, with final physical hand and any streamed cut."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
L=ROOT/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round104')]
from panel104 import run,verify,continued

DEVELOP=[
 ('quaver','Gm','3/4','chaconne',101,'G2*3 | Bb2:6*3 | C3*3 | D3:#3*3 | Eb3*3 | C3*3 | D3:#3*3 | G2*3'),
 ('climb','C','3/4','chaconne',93,'C3*3 | F3*3 | E3:6*3 | A2*3 | G2*3 | D3*3 | B2:6*3 | C3*3'),
 ('question','Am','3/2','passacaille',87,'A2*6 | E3*6 | F3*6 | C3*6 | D3*6 | B2:6*6 | E3:4-#3*6 | A2*6'),
 ('plain','F','3/2','passacaille',97,'F3*6 | D3*6 | G2*6 | A2:6*6 | Bb2*6 | E3:6*6 | C3*6 | F2*6'),
 ('step','D','6/8','sicilienne',68,'D3*3 | B2*3 | E3*3 | F#3:6*3 | G3*3 | D3:6*3 | A2*3 | D3*3'),
 ('rest','Em','4/4','air',60,'E3*4 | A2*4 | G2:6*4 | C3*4 | D3*4 | F#3:6*4 | B2:#3*4 | E3*4'),
 ('large','Bb','4/4','air',60,'Bb2*4 | G2*8 | C3*4 | D3:6*4 | Eb3*8 | C3*4 | F3*4 | Bb2*4'),
 ('high','C','3/4','chaconne',83,'C3*3 | A3*3 | D3*3 | G3*3 | E3:6*3 | F3*3 | G3*3 | C3*3'),
]

def cases(bank=DEVELOP,first=1410000,n=4):
    for i,(label,key,meter,style,bpm,text)in enumerate(bank):
        for j in range(n):
            cfg=dict(text=text,key=key,meter=meter,style=style,school=('couperin','continuo','diruta','santamaria')[j%4],
                     bpm=bpm,seed=first+32*i+j,passes=1,instrument='harpsichord',timing='inegal'if j%4==0 else'micro',closing='key')
            for level in (1.,.75,.5,.25,0.):
                yield label+'-'+str(j)+'-'+str(int(100*level)),dict(cfg,florid=level)

def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,default=lambda x:x.item()).encode()).hexdigest()

def snap(p,c):
    import keyaudit,reader
    from r029 import join29
    r=verify(p,c)
    tr=p['round024']
    t=tr.get('join29');h=t and t['after']
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clk=keyaudit.clock(tempo)
    if t:
        body=h['body']
        if t['keep']:assert join29.state_of(h)==body
        start=body['starts'][-1];width=body['physical']['cut']-start
        finger=[dict(x,tick=x['tick']-start,end=x['end']-start)for x in body['physical']['rows']if x['tick']>=start]
    else:
        width=round(p['length']*960);finger=p['fingering']['assignments']
    ns=sorted((x['tick'],x['end'],x['pitch'],x['track'])for x in finger)
    import figcheck
    issued=[[m,a/960,(b-a)/960,int(h==0)]for a,b,m,h in ns]
    fig=figcheck.check(c['text'],p['sig'],issued,.01)
    slots=[]
    for i,(s,line)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        a=round(s['t']*960);b=round((s['t']+s['d'])*960)
        if a>=width:break
        rows=[(t,u,m)for t,u,m,k in ns if k==2 and a<=t<b]
        sounding=[(t,u,m)for t,u,m,k in ns if k==2 and t<b and u>a]
        ms=lambda x:round((clk(x)-clk(a))/960000,2)
        spans=[[ms(x),ms(y),m]for x,y,m in sounding]
        fingers=[[x['tick'],x['end'],x['pitch'],x['finger']]for x in finger if x['track']==2 and a<=x['tick']<b]
        words=[(ms(x),ms(y),m)for x,y,m in rows]
        grouped=[]
        for x,y,m in words:
            if not grouped or x-grouped[-1][0]>60:grouped.append([x,[]])
            grouped[-1][1].append(m)
        typ=line.get('type')
        label=line.get('family')
        keys=sorted(s['pcs'])
        change=line.get('couple170')
        if change:
            assert all(tuple(n)in rows for n in change['notes'][:-1]),(i,change,rows)
            last,u,m=change['notes'][-1]
            # The resolved home key can carry over a common-tone join.
            assert any((a,pitch)==(last,m) and (off==u or u==b and off>u)for a,off,pitch in rows),(i,change,rows)
        roles=[]
        for v in keys:
            if v==s['b']%12:continue
            cover=sum(min(b,y)-max(a,x)for x,y,m in sounding if m%12==v)/(b-a)
            roles.append([v,round(cover,4)])
        slots.append(dict(i=i,event=s['event'],bass=s['b'],role=s['role'],duration=s['d'],pcs=keys,
                     grip=s['voicing'],action=line.get('action'),kind=typ,family=label,
                     mark=bool(line.get('passage113')),denied=bool(line.get('simplified')),omit=i in tr['omit'],
                     wave=bool(line.get('flow54')),speaking=line.get('speaking',{}).get('groups',[]),change=change,
                     spans=spans,fingers=fingers,contacts=words,groups=grouped,ms=ms(b),roles=roles,tick=a,stop=b,
                     tags=sorted(set(line)&{'prior','entry14','head','exit','dance119','clausula09','sparse','open_passage','mr04','flow54','return70','grip04','landing63','inside107','withdrawals15','meter_mask','hold15','fork'})))
    return dict(seed=p['seed'],midi=r['midi'],all=digest(ns),lower=digest([n for n in ns if n[-1]!=2]),
                hits=fig['hits'],wanted=fig['total'],correctBass=fig['bass']['pitches_and_onsets_match'],
                lhTurns=len(tr.get('bass104',[])),join=t and t['pause_ms'],tempo=digest(tempo),bass=digest(p['bass']),
                positions=digest(p['structure']),finger=digest(finger),level=c['florid'],n=len(ns),slots=slots,
                prior=t and t['before'],after=h and h['digest'],trace=tr.get('variation106')),h

def read(c):
    import reader
    try:p=reader.chains(**c)
    except ValueError as exc:return {'failed':str(exc)[:180]},None
    return snap(p,c)

def capture(v,arm='normal',name='dev'):
    spec=run.init(v)
    if arm!='normal':
        import pilot170
        pilot170.install(arm)
    data={};tests=list(cases())
    if name=='historic':tests=[(k,c)for k,c in tests if c['florid']==1.]
    elif name!='dev':
        from more170 import extra
        tests=list(extra(name))
    from time import perf_counter
    for j,(key,c)in enumerate(tests):
        t=perf_counter()
        data[key],_=read(c)
        data[key]["wall"]=round(perf_counter()-t,6)
        if (j+1)%20==0:print(name,v,arm,j+1,flush=True)
    result=dict(version=v,pin=spec['after_sha256'],arm=arm,inputs=digest(tests),rows=data)
    run.write(L/(v+'-'+name+'-'+arm+'.json.gz'),result)
    print('done',v,name,len(data),sum('failed'in r for r in data.values()),flush=True)

def load(v='165',arm='normal',name='dev'):
    f=json.loads(gzip.decompress((L/(v+'-'+name+'-'+arm+'.json.gz')).read_bytes()))
    assert f['pin']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    return f['rows']
if __name__=='__main__':capture(*sys.argv[1:])
