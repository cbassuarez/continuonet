"""Mechanical audit of the hand over a moving sixth and its actual resolution."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(PRE/'round077'))
import terminal77 as src
from terminal77 import run,pan
OUT=D.parents[1]/'local/round080/held'
KEYS=dict(src.test.KEYS,Bm=('B2','E3','G3','F#3','#',6),Gm=('G2','C3','Eb3','D3','#',2))
METERS=[(4,2,2),(3,1,2),('6/8',2,1),(2,1,1)]
SCHOOLS=('continuo','diruta','couperin','santamaria')
def probes(arm):
    if arm=='312':
        import legacy06
        for j in range(10):
            c=legacy06.preset('312')
            if j:c['seed']=808300+j
            yield '312','written',c
        return
    if arm=='controls':
        for i,(tag,a,b)in enumerate([('octave','C3:863','B2:85#3'),('altered','C3:b6','B2:85#3'),
            ('ascending','A#2:6','B2:85#3'),('letter','B#2:6','Bn2:85#3'),('other','F3:6','E3:853'),
            ('suspension','C3:7-6','B2:85#3'),('seventh','C3:763','B2:85#3'),('direct','A2:853','B2:85#3')]):
            for j in range(12):
                yield tag,'written',dict(text=f'E3*2 G2:6*2 | {a}*2 {b}*2',key='Em',meter=4,bpm=(69,88,105)[j%3],
                    instrument='organ'if j%3==0 else 'harpsichord',timing='micro',school=SCHOOLS[j%4],
                    passes=1,seed=808100+i*12+j)
        return
    for i,(key,(home,sub,above,root,mark,pc))in enumerate(KEYS.items()):
        for j in range(32):
            pos='stop'if j<16 else 'internal' if j<24 else 'repeat'
            if arm not in (key,'all',pos):continue
            meter,pre,last=METERS[j%4]
            if j%4==0 and (j//4)%2:pre,last=1,3
            for k in ('V','v'):
                fig='85'+(mark if k=='V'else '')+'3'
                sixth='63'if (i+j//2)%2 else '6'
                text=f'{home}*{pre} {sub}*{last} | {above}:{sixth}*{pre} {root}:{fig}*{last}'
                c=dict(key=key,meter=meter,bpm=(63,81,104)[(i+j)%3],instrument=('organ'if (i+j)%5==0 else 'harpsichord'),
                       timing='micro',school=SCHOOLS[(j//4+i)%4],passes=2 if pos=='repeat' else 1,
                       text=text,seed=807000+i*32+j)
                if pos!='stop':c['finish']=home+'*'+str(pre+last)
                yield pos,k,c

def mark(p,i,notes,clock,events):
    a,b=p['structure'][i:i+2]
    x,t,z=[round(v*960)for v in (a['t'],b['t'],b['t']+b['d'])]
    thirds=a['degrees'][3];sixth=a['degrees'][6];pc=b['b']%12
    degree=(b['degrees'][3]-pc)%12
    def ms(v,w):return round((clock(w)-clock(v))/960000,4)
    near=[r for r in notes if r[0]<z and r[1]>x]
    upper=[r for r in near if r[3]==2]
    approach=[r for r in upper if r[0]<t]
    hits=[m for l,u,m,h in approach if m%12==a['b']%12]
    bass=any(l==t and h==0 and m==b['b'] for l,u,m,h in near)
    moves=[(m,m+2) for l,u,m,h in approach if u==t and m%12==sixth
        and any(r==t and n==m+2 and n%12==pc for r,q,n,k in upper)]
    ticks=sorted({x,t}|{m for l,u,_,h in near for m in(l,u)if x<m<t})
    spans=[]
    for l,u in zip(ticks,ticks[1:]):
        active={m%12 for v,w,m,h in approach if v<=l<w}
        if ({thirds,sixth}<=active and any(v<=l<w and not h and a['b']==m for v,w,m,h in near)):
            if spans and spans[-1][1]==l:spans[-1]=(spans[-1][0],u)
            else:spans.append((l,u))
    sounding={(m-pc)%12 for l,u,m,h in upper if l<=t+(z-t)//5<u}
    other=any((m-pc)%12==7-degree for l,u,m,h in upper if u>t)
    contact=[n for n in events if n['hand']=='R']
    counts=lambda j,k:Counter(n['kind']for n in contact if j<=n['start']<k)
    return dict(i=i,prior=a['b'],root=b['b'],onset=x,join=t,end=z,degree=degree,attacked=bass,
        directed=moves,wrong=other,early=degree in sounding and 7-degree not in sounding,hits=hits,
        forced=a['b']%12 in a['must'],grips=[a['voicing'],b['voicing']],
        before=counts(x,t),after=counts(t,z),duration=ms(x,t),ring=ms(t,z),
        maxJoint=max([ms(l,u)for l,u in spans]+[0]),totalJoint=sum(ms(l,u)for l,u in spans))
def measure(pos,k,c):
    import reader,keyaudit,substitution15,mr09
    try:p=reader.chains(**c)
    except ValueError as ex:return dict(refusal=str(ex)[:138])
    raw=reader.verified24(p);notes,tempo,ppq=dec=keyaudit.decode(raw)
    rows=p['fingering']['assignments'];tr=p['round024']
    assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert sorted((r['tick'],r['end'],r['pitch'],r['track'])for r in rows)==notes
    assert mr09.verify(p,dec)==p['mr09']['joined']
    doc=reader.performance(p)
    assert p['key']==c['key']==doc['primary']and doc['midi']==pan.sha(raw)
    assert all(r['primary']==c['key']for r in doc['events'])
    assert sorted((v['start'],v['stop'],v['pitch'],v['track'])for v in doc['contacts'])==notes
    cadence=p['cadential'];indices=[r['approach']for r in cadence['cadences']if r['kind']=='phrygian']
    if pos in ('repeat','internal','stop'):assert indices==([2,6] if pos=='repeat'else[2]),indices
    targets=[mark(p,i,notes,keyaudit.clock(tempo),doc['contacts'])for i in indices]
    if k!='written':
        assert all(r['root']%12==KEYS[c['key']][-1]and r['degree']==(4 if k=='V'else 3)for r in targets)
    if pos=='312':
        accents=[round(r['arrival']*960)for r in cadence['hemiolas']]
        assert len(targets)==4 and len(accents)==2
        for r in targets:r['hemiola']=r['join'] in accents
        assert sum(r['hemiola'] for r in targets)==2
    def norm(q):
        return {a:b for a,b in q.items()if a!='voicing'}
    return dict(midi=doc['midi'],hands=rows,clock=pan.fp(tempo),targets=targets,contacts=len(notes),
        score=pan.fp([p['key'],p['expanded'],p['bass'],p['registration'],
            p['meter'],[norm(z)for z in p['structure']]]),
        landing=(tr.get('performance54')or{}).get('ending'),repair=tr['details'].get('sixth80'),
        motions=p['counterpoint']['required_motion'],hemi=cadence['hemiolas'])
def path(v,arm):return OUT/(v+'-'+arm+'.json.gz')
def main(v,arm):
    spec=run.init(v);records=[];s=Counter()
    for pos,k,c in probes(arm):
        result=measure(pos,k,c)
        records.append(dict(name=pos,degree=k,score=pan.fp(c),seed=c['seed'],result=result))
        s['calls']+=1;s['refused']+=int('refusal'in result)
        for t in result.get('targets',()):
            s['total']+=1;s['doubled']+=bool(t['hits']);s['direct']+=bool(t['directed'])
        if not len(records)%24:print(v,arm,s,flush=True)
    print(v,arm,s,flush=True)
    run.write(path(v,arm),dict(archive=spec['after_sha256'],arm=arm,records=records,
               script=pan.sha(Path(__file__).read_bytes()),plan=pan.sha((D/'HELD.md').read_bytes())))
def read(v,arm):
    x=json.loads(gzip.decompress(path(v,arm).read_bytes()))
    assert x['archive']==json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert x['script']==pan.sha(Path(__file__).read_bytes()) and x['plan']==pan.sha((D/'HELD.md').read_bytes())
    assert x['arm']==arm
    return x['records']
if __name__=='__main__':main(*sys.argv[1:])
