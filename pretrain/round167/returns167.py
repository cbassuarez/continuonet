"""Independent AB(A) returns, genuine prior readings separated by eight or sixteen events."""
from collections import Counter
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys,json,gzip
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round163')]
from capture163 import run,digest

# A and two contrasting episodes. The cadence in A ends in the primary key.
BANK=[
 ('perch','Dm','4/4','air',4,'D3 F3 G3 E3:6 A2:# Bb2 A2:# D3',
        'F3 C3 D3 G2 Bb2 G2 A2:# D3','C3 G2 C3 Bb2 A2 D3 G2 A2:#'),
 ('lever','G','3/4','chaconne',3,'G2 C3 A2 D3 E3 C3 D3 G2',
        'C3 E3:6 D3 G2 B2:6 C3 A2 D3','E3 D3 B2:6 A2 G2 E3 C3 D3'),
 ('keys','F','6/8','sicilienne',3,'F3 A2:6 Bb2 G2 C3 D3 C3 F2',
        'Bb2 G2 A2:6 C3 F3 D3 Bb2 C3','D3 F3 A2:6 G2 Bb2 D3 A2:6 C3'),
 ('shade','Em','3/2','air',6,'E3 C3 A2 F#2:6 G2 A2 B2:# E3',
        'G2 C3 A2 D3 G2 E3 F#3:6 B2:#','C3 B2 F#3:6 G2 A2 B2 C3 B2:#'),
 ('return','D','2/2','air',4,'D3 F#3:6 G2 B2 A2 E3 A2 D3',
        'G2 A2 B2 D3 E3 G2 F#2:6 A2','E3 G2 A2 F#2:6 D3 G2 E3 A2')
]

def programs():
    for i,(name,key,meter,style,w,a,b,c)in enumerate(BANK):
        for j,(width,middle)in enumerate(((w,b),(w/2,b+' '+c),(w,b+' '+c))):
            for k,(bpm,instrument,amount)in enumerate(((55,'harpsichord',1.),(73,'harpsichord',.75),
                                (87,'harpsichord',1.),(69,'organ',1.))):
                def write(xs,d):
                    join=[]
                    for u,t in enumerate(xs.split()):
                        if u and (u*d)%w==0:join.append('|')
                        join.append(t+'*'+format(d,'g'))
                    return ' '.join(join)
                config=dict(key=key,meter=meter,style=style,bpm=bpm,instrument=instrument,florid=amount,
                    school=('continuo','diruta','couperin','santamaria')[(k+i)%4],timing='micro',
                    passes=1,closing='key',seed=1363000+100*i+16*j+2*k)
                yield f'{name}-{j}-{k}',config,write(a,w),write(middle,width)

def words(t):return [x for x in t.split()if x!='|']
def request(cfg,text,next_text=None,after=None):
    c=dict(cfg,text=text,continuation=dict(after=after,keep=None))
    if next_text:
        c['finish']=' '.join(words(next_text)[:2])
        c['continuation']['keep']=len(words(text))
    return c

def remember(p,archive,label,next_label,form):
    from r029.join29 import state_of
    from r024.ledger24 import fingerprint
    state=deepcopy(state_of(p['round024']['join29']['after']))
    hand=state['physical'];start=state['starts'][-1]
    keys=sorted([o['tick']-start,o['pitch']]for o in hand['rows']
                if o['track']==2 and start<=o['tick']<hand['cut'])
    item=dict(ticks=hand['cut']-start,keys=keys)
    archive[label]=(state.pop('form106'),item)
    if next_label in archive:state['form106']=archive[next_label][0]
    state['strains']=dict(score=form,focus=next_label,heard={k:v[0]for k,v in archive.items()},
                         recall={k:v[1]for k,v in archive.items()})
    return dict(body=state,digest=fingerprint(state))

def one(c,verify_named=False):
    from r121 import phrase121
    from r029 import join29
    from r029.contact import contact29
    from r106 import form106
    from r113 import passage113
    import reader,keyaudit,substitution15
    original=phrase121.earlier
    queries=[];check=digest(c)
    def observed(p,i,cont=None):
        result=original(p,i,cont)
        if verify_named:
            e=p.env;score=passage113.shape(e)
            if cont is None:
                req=passage113._request.get()
                if not req:
                    assert result is None
                    return result
                _,cont=req
            pairs=form106.statements(score,cont.get('keep'))
            expected=None
            if pairs:
                a,b=pairs[0];previous=form106.past(cont)
                if a<=e.sl[i].event<b and previous.get('score')==form106.identity(score,a,b,form106.words(score)):
                    body=cont['after']['body'];packet=body['strains']
                    prior=packet['recall'][packet['focus']]
                    left=p.a-form106.at(score,a)
                    notes=[(tick-left,m)for tick,m in prior['keys']if left<=tick<left+p.b-p.a]
                    if len(notes)>=3:expected=('across',notes)
            assert result==expected,(i,result,expected)
        queries.append([i,sys._getframe(1).f_globals['__name__'],result])
        return result
    with patch.object(phrase121,'earlier',observed):p=reader.chains(**c)
    assert check==digest(c)
    raw=reader.verified24(p)
    d=keyaudit.decode(raw)
    assert keyaudit.scan(*d)['passed']and substitution15.verify(*d,p['fingering']['assignments'])
    notes,tempo,_=d
    t=p['round024'];j=t['join29']
    assert j['before']==(c['continuation']['after']or{}).get('digest')
    hand=j['after']['body']
    assert contact29._valid(hand['physical'])
    assert t['sha256']==reader.performance(p)['midi']
    start=hand['starts'][-1]
    emitted=sorted([n['tick']-start,n['end']-start,n['pitch'],n['track']]for n in hand['physical']['rows']if n['tick']>=start)
    assert all(row[0]<row[1]<=hand['physical']['cut']-start for row in emitted)
    return p,dict(seed=p['seed'],midi=t['sha256'],physical=digest(hand['physical']),
            pause=j['pause_ms'],notes=emitted,lower=digest([n for n in emitted if n[-1]!=2]),
            role=t['variation106'][0]['previous'],tempo=digest(tempo),queries=queries,
            bass=digest(p['bass']),clock=digest([r['mpb']for r in p['trajectory']]),
            score=digest(p['structure']))

def assemble(case):
    name,c,a,b=case
    archive={}
    form=digest([a,b,c['key'],c['meter']])
    p,x=one(request(c,a,b))
    state=remember(p,archive,'A','B',form)
    q,y=one(request(dict(c,seed=c['seed']+1),b,a,state))
    state=remember(q,archive,'B','A',form)
    assert x['role']==y['role']==0
    return request(c,a,None,state),dict(a=x,b=y)

def capture(v):
    spec=run.init(v)
    from r029 import join29
    from r121 import phrase121
    out={}
    for case in programs():
        name=case[0]
        try:
            c,r=assemble(case)
            p,z=one(c,v=='167')
        except __import__('reader').NoReading as e:
            out[name]=dict(failed=str(e)[:200])
        else:
            assert z['role']==1 and z['seed']==case[1]['seed']
            body=c['continuation']['after']['body']
            out[name]=dict(before=digest(body),earlier=digest(r['a']),preceding=digest(r['b']),
                stages=body['stages'],request=digest(c),current=z)
            if v=='167':
                # Withhold just the addressed contacts, retain both summary and recent hand.
                from r167 import named167
                with patch.object(named167,'contacts',return_value=[]):
                    try:other=one(c)[1]
                    except __import__('reader').NoReading as e:other=dict(failed=str(e)[:200])
                out[name]['without']=other
        if len(out)%5==0:print(v,len(out),sum('failed'in u for u in out.values()),flush=True)
    run.write(L/f'{v}-returns.json.gz',dict(source=spec['after_sha256'],inputs=digest(list(programs())),rows=out))
def read(v):
    doc=json.loads(gzip.decompress((L/f'{v}-returns.json.gz').read_bytes()))
    assert doc['source']==json.loads((P/f'round{v}/candidate.json').read_bytes())['after_sha256']
    assert doc['inputs']==digest(list(programs()))
    return doc['rows']
if __name__=='__main__':capture(sys.argv[1])
