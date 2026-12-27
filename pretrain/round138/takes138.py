"""Joined readings are the actual scheduled keys, with the two discarded events removed."""
from pathlib import Path
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v))for v in ('129','137','104','120','029')]
from check129 import run,generate,verify
from new137 import cases
from panel104 import reading,save
from panel120 import report

def selections():
    for label,tag,key in [('prepare','fresh','seventh-0-3'),('division','later','fourth-6-1'),
                          ('promise','later','ninth-4-0'),('thin','transfer','ninth-Cm-0-0'),
                          ('evaded','new','09-0')]:
        jobs=cases()if tag=='new'else generate(tag)
        _,a,b=next(x for x in jobs if x[0]==key)
        yield label,tag,key,a,b

def join(name,tag,key,a,b):
    import reader
    from clock29 import append,verify as hands
    take=dict(rounds=1,notes=[],bass=[],length=0.)
    seq=None;after=None;traces=[];parts=[]
    for config in (a,b):
        c=config if after is None else dict(config,continuation=dict(after=after,keep=None))
        p=reader.chains(**c)
        proof=verify(p,c)
        j=p['round024']['join29']
        assert j['before']==(after and after['digest'])and j['source']==proof['midi']
        cut=j['keep'];pause=j['pause_ms'];after=j['after']
        seq=append(seq,after['body']['physical'],pause)
        t=reading(p)
        origin=take['length']+pause/1000
        stop=t['bass'][cut]if cut else t['length']
        take['bass'].extend(origin+x for x in t['bass'][:cut])
        kept=[[m,origin+x,origin+min(stop,y),h]for m,x,y,h in t['notes']if not cut or x<stop-.01]
        assert len(kept)==j['notes']
        take['notes'].extend(kept)
        take['length']=origin+stop
        parts.append(dict(seed=p['seed'],midi=proof['midi'],hand=after['digest'],pause=pause,
                          cut=cut,mode=j['mode'],keys=len(kept)))
        traces.append(j)
    proof=hands(seq,take['notes'],take['length'])
    earlier,j=traces
    if name=='prepare':assert earlier['preview136']
    if name=='thin':assert j['mode']=='thin'and j['grip137']
    if name=='promise':assert j['debt135']
    if name=='division':assert j['moving132']and p['voicelines'][0]['division_verified']
    if name=='evaded':assert j['evaded138']
    else:assert j['entry129']
    assert j['after']['body']['closed'] and j['after']['body']['stages']==2
    # Include the last full chord before the cut and the resolution.
    start=take['bass'][earlier['keep']-1]
    end=min(take['length'],origin+t['bass'][2]+.42)
    targets=[n for n in take['notes']if start<=n[1]<end]
    cfg=dict(b,text=a['text']+' | '+b['text'],seed=a['seed'],passes=1)
    return cfg,take,dict(tag=tag,item=key,start=start,stop=end,arrival=origin,witness=targets,
             parts=parts,sha256=proof['witness'],hand=proof)

def build(v):
    spec=run.init(v)
    import reader
    sys.argv[1]=str(Path.cwd())
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    packet=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    def add(label,c,t,ordinary,detail):
        name='source-r138-'+label
        bank['takes'][name]=dict(config=c,take=t)
        packet['cases'][name]=dict(label=label,ordinary=ordinary,seed=c['seed'],instrument=c['instrument'],
                    contacts=len(t['notes']),seconds=t['length'],events=len(t['bass']),**detail)
        print(label,len(t['notes']),round(t['length'],2),flush=True)
    for name,sign,third in [('major','n',59),('minor','',58)]:
        c=dict(report,closing='key',key='Cm',bpm=73,florid=1.,text=f'C3*2 F2:6*2 | Ab2:763*2 G2:85{sign}3*2')
        p=reader.chains(**c);info=verify(p,c)
        t=dict(reading(p),rounds=1)
        assert [list(s['voicing'])for s in p['structure'][-2:]]==[[55,60,65],[55,third,62]]
        assert [r[0]for r in p['bass'][-2:]]==[44,43]
        hit=[n for n in t['notes'] if n[1]>=t['bass'][-2]]
        assert any(m==third and a>=t['bass'][-1]for m,a,b,r in hit)
        add(name,c,t,True,dict(sha256=info['midi'],start=t['bass'][-2],stop=t['length'],
             arrival=t['bass'][-1],witness=hit))
    if v=='138':
        for name,tag,key,a,b in selections():
            c,t,details=join(name,tag,key,a,b)
            add(name,c,t,False,details)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='138'else'before.json'),packet)
if __name__=='__main__':build(sys.argv[1])
