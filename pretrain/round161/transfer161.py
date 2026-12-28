"""Complete note and finger comparisons on new basses, at the deployed instrument settings."""
from pathlib import Path
import sys,json,gzip
from collections import Counter
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round160'),str(P/'round153')]
from forroom160 import reading,stimuli,save,pin
from compare160 import effects,measure,write
from space159 import run,packet,verify,digest
from exercises153 import section_seeds
BANK=[
 ('shift','G','3/4','chaconne','G2*3 | B2:6*3 | C3*3 | A2*3 | D3*6 | E3*3 | C3*3 | D3*3 | G2*3'),
 ('quiet','F','4/4','air','F3*4 | D3*4 | Bb2*12 | C3*4 | A2:6*4 | Bb2*4 | C3*2 F2*2'),
 ('around','Am','4/4','toccata','A2*8 | C3:6*4 | E3*4 | F3*8 | C3*4 | D3*4 | E2:#*4 | A2*4'),
 ('rise','Dm','3/2','air','D3*6 | F3:6*6 | G3*6 | E3*6 | C3*3 F3*3 | G3*6 | A2:#*6 | D3*6'),
 ('turn','Bb','6/8','sicilienne','Bb2*3 | C3*3 | D3:6*3 | Eb3*6 | C3*3 | Bb2*3 | F3*3 | Bb2*3'),
 ('plain','C','2/4','air','C3*2 | E3:6*2 | F3*2 | D3*4 | G3*2 | C3*2 | F2*2 | G2*2 | C3*2'),
 ('third','Gm','3/4','passacaille','G3*3 | D3*3 | Bb2:6*3 | C3*3 | Eb3*3 | D3:#*3 | C3*3 | D3:#*3 | G2*3'),
 ('extent','A','4/4','air','A2*4 | D3*8 | F#3:6*4 | G#3:6*4 | E3*4 | C#3:6*4 | D3*2 E3*2 | A2*4'),
 ('low','Em','3/4','chaconne','E2*6 | G2:6*3 | A2*6 | B2:#*3 | C3*3 | A2*3 | F#2:6*3 | B2:#*3 | E3*3'),
 ('fall','Cm','4/4','air','C3*4 | Eb3:6*4 | F3*8 | D3:6*4 | Bb2*4 | Ab2*4 | G2:#*4 | C3*4'),
]
def sources(tag):
    for i,(name,key,meter,style,score)in enumerate(BANK):
        def c(seed,bpm,amount=1.,instrument='harpsichord',**options):
            return dict(seed=seed,key=key,meter=meter,style=style,text=score,florid=amount,instrument=instrument,
                school=('continuo','diruta','couperin','santamaria')[(seed+i)%4],timing='micro',
                bpm=bpm,closing='key',passes=1,**options)
        if tag=='initial':
            for mode,j,u in section_seeds(1260000+i*1900,2):
                yield f'{name}-draw-{mode}-{j}',c(u,(53,87)[j])
        elif tag=='ordinary':
            for j in range(20):
                yield f'{name}-ordinary-{j}',c(1279100+i*20+j,(61,94,49,80,104)[j%5],(1.,.75,1.,.5)[j//5])
        elif tag=='asked':
            n=1279300+i*6
            for k,m in enumerate(('wave','fan','circle','arc')):
                yield f'{name}-asked-{m}',c(n+k,54,stroke=dict(mode=m,event=0,count=3))
            yield name+'-off',c(n+4,55,0.)
            yield name+'-organ',c(n+5,55,instrument='organ')
        else:raise ValueError(tag)

def play(c):
    import reader,record,keyaudit
    try:p=reader.chains(**c)
    except ValueError as exc:return dict(failed=str(exc)[:120])
    r=verify(p,c)
    notes,tempo,unit=keyaudit.decode(reader.verified24(p))
    first=p['round024'].get('performance54',{})
    t=reading(p);sec=record.clock(p)[1]
    ns=[(n,round(m['on']*960),round(m['end']*960),m['hand'])for n,m in zip(t['notes'],p['actions'],strict=True)]
    slots=packet(p,notes,tempo)
    changes={};total=0
    for x in slots:
        f=x['flow']
        for j,u,w in f.get('ring160',[]):
            changes[f['times'][j-2],f['pitches'][j-2]]=u,w
            total+=1
    assert total==len(changes)
    def hand(r):
        k=r['tick'],r['pitch']
        if k not in changes or r['track']!=2:return r
        u,w=changes[k]
        assert r['end']==w
        return dict(r,end=u)
    hands=sorted((hand(x)for x in p['fingering']['assignments']),key=lambda x:(x['tick'],x['track'],x['pitch']))
    played={k:v for k,v in first.items()if k not in ('attempts','reference')}
    marks=digest([[(k,v)for k,v in f.items()if k!='ring160']for s in p['voicelines']if (f:=s.get('flow54'))])
    return dict(midi=r['midi'],clock=digest(tempo),lower=digest([n for n in notes if n[-1]!=2]),
        grip=digest(p['structure']),seed=p['seed'],hands=digest(hands),count=len(notes),selected=digest(played),
        mode=(first.get('roll')or{}).get('mode'),marks=marks,changes=total,
        failures=[x for x in first.get('attempts',[])if x.startswith('carry')],slots=slots,
        scheduled=dict(notes=ns,slots={i:[sec(s['t']),sec(s['t']+s['d'])]for i,s in enumerate(p['structure'])}))

def path(v,tag):return L/f'other-{v}-{tag}.json.gz'
def record(v):
    assert pin('161')in (D/'TRANSFER.md').read_text()
    spec=run.init(v)
    for tag in ('initial','ordinary','asked'):
        cases=list(sources(tag));rows={}
        for k,c in cases:
            try:rows[k]=play(c)
            except Exception:
                print(k,c,flush=True)
                raise
            if len(rows)%15==0:print(tag,v,len(rows),flush=True)
        run.write(path(v,tag),dict(inputs=digest(cases),rows=rows,archive=spec['after_sha256']))

def read(v,tag):
    data=json.loads(gzip.decompress(path(v,tag).read_bytes()))
    assert data['inputs']==digest(list(sources(tag)))and data['archive']==pin(v)
    return data['rows']

def compare():
    a={};b={};panel={}
    for tag in ('initial','ordinary','asked'):
        left,right=read('158',tag),read('161',tag)
        assert left.keys()==right.keys()and len(left)==dict(initial=80,ordinary=200,asked=60)[tag]
        stats=Counter()
        modes=Counter()
        for k,c in sources(tag):
            first=left[k];later=right[k]
            stats['calls']+=1
            if 'failed'in first:
                assert first==later
                stats['failed']+=1
                continue
            assert not first['changes']
            for key in ('seed','clock','lower','count','hands','selected','marks','grip','mode'):
                assert first[key]==later[key],(k,key)
            m=later['mode']
            active=bool(later['changes'])
            assert active==(first['midi']!=later['midi'])
            if k.endswith(('-off','-organ'))or m=='wave':assert not active
            stats.update(contacts=later['count'],roll=int(bool(m)and m!='elide'),
                       changed=int(active),extended=later['changes'],declined=len(later['failures']))
            if m:modes[m]+=1
            if active:modes['changed-'+m]+=1
            a[k]=first;b[k]=later
        panel[tag]=dict(counts=stats,modes=modes)
        print(tag,stats,modes)
    result=dict(panels=panel,inputs=digest([list(sources(t))for t in panel]),
                source=pin('158'),trial=pin('161'))
    def schedules(z):return {k:v['scheduled']for k,v in z.items()}
    one,two=schedules(a),schedules(b)
    rows=stimuli(one,two,b)
    result.update(effects(a,b,measure(),one,two))
    return result,rows

if __name__=='__main__':
    if sys.argv[1].isdigit():record(sys.argv[1])
    else:
        result,rows=compare()
        write(result,D,'exposure-others')
        save('161',rows,'other')
