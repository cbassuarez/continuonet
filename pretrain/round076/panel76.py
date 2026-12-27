"""Ordinary two-voice alternatives in the retained seventh exercise, audited on physical MIDI."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(PRE/'round062'))
from motion import run
from motion.run import pan
KEYS={'Cm':('C3','F2','Ab2','G2','n',7),'Fm':('F3','Bb2','Db3','C3','n',0),
      'Dm':('D3','G2','Bb2','A2','#',9),'Am':('A2','D3','F3','E3','#',4)}
METERS={4:(2,2),3:(2,1),'6/8':(1,2)}
def sample(key,start=0,count=6):
    home,sub,above,goal,sign,pc=KEYS[key]
    for j,(meter,(pre,length))in enumerate(METERS.items()):
        for last in [False,True]:
            for sample in range(start,start+count):
                seed=761000+sample+100*j+50*int(last)
                for degree in ('v','V'):
                    alt=sign if degree=='V'else ''
                    text=f'{home}*{pre} {sub}:6*{length} | {above}:763*{pre} {goal}:85{alt}3*{length}'
                    cfg=dict(text=text,key=key,meter=meter,bpm=[68,86,108][(sample//2)%3],instrument=('harpsichord','organ')[sample%2],
                             timing='micro',school='continuo',seed=seed,passes=1 if last else 2)
                    if not last:cfg['finish']=home+'*'+str(pre+length)
                    yield cfg,degree
def mark(p,doc,raw,i,degree):
    import keyaudit
    ns,tempo,ppq=raw
    a,b=p['structure'][i-1:i+1];e=doc['events'][i]
    pc=KEYS[p['key']][-1];kind=4 if degree=='V'else 3
    role='end'if i==len(p['structure'])-1 else 'turn'if p['structure'][i+1]['cycle']!=b['cycle']else 'penult'
    prior=set([0,5,10]);goal=set([0,kind,7])
    # Relative to the dominant, the 763 over its upper semitone is pc, pc+5 and pc+10.
    clock=keyaudit.clock(tempo)
    start,t,end=[round(q*ppq)for q in (a['t'],b['t'],b['t']+b['d'])]
    assert a['b']-b['b']==1 and b['b']%12==pc and b['degrees'][3]==(pc+kind)%12
    checked={}
    def grip(x,y,z,slot,wanted):
        assert (x,z['b'])in {(a,m) for a,u,m,h in ns if h==0}
        pads=[v for v in ns if v[0]<y and v[1]>x]
        points=sorted({x,y}|{r for a,u,m,h in pads for r in (a,u) if x<r<y})
        def interval(at):
            right={m for a,u,m,h in pads if h==2 and a<=at<u}
            low=any(h==0 and m==z['b']and a<=at<u for a,u,m,h in pads)
            thirds={(m-pc)%12 for m in right}
            return ((low and right==set(z['voicing'])),low and wanted<=thirds,
                    len(right),kind in thirds,(7-kind) in thirds)
        def dur(x,y):return (clock(y)-clock(x))/(1e3*ppq)
        minutes=[(dur(j,k),interval(j))for j,k in zip(points,points[1:])]
        extra=Counter(c['kind']for c in doc['contacts']if c['hand']=='R'and x<=c['start']<y and
                      c['kind']not in ('place','spread','resolution'))
        return dict(full={(m-pc)%12 for m in z['voicing']}==wanted,
                    grip=round(sum(r for r,s in minutes if s[0]),3),
                    classes=round(sum(r for r,s in minutes if s[1]),3),
                    duration=round(dur(x,y),3),available=round(sum(r for r,s in minutes if s[2] in (2,3)),3),
                    third=round(sum(r for r,s in minutes if s[3]),3),other=round(sum(r for r,s in minutes if s[4]),3),
                    inside=extra,early=interval(x+(y-x)//5)[3:])
    x=grip(start,t,a,i-1,prior);y=grip(t,end,b,i,goal)
    delta={0:0,5:kind-5,10:-3}
    directed=x['full'] and [m+delta[(m-pc)%12]for m in a['voicing']]==list(b['voicing'])
    held=sum(h==2 and m%12==pc and l<t<u for l,u,m,h in ns)
    dest=e['destination']or{}
    local=dest.get('degree')==degree and dest.get('primary')==p['key']and dest.get('local_pc')==pc
    ok=directed and held==1 and y['full']and bool(y['grip']and x['grip'])and local
    return dict(slot=i,role=role,old=x,new=y,local=local,held=held,directed=directed,
                chord=bool(ok),shape=[list(a['voicing']),list(b['voicing'])],destination=dest,
                marked=[x['kind']for x in e['cadences']])
def check(cfg,degree):
    import reader,keyaudit,substitution15
    case=dict(cfg=cfg,degree=degree)
    try:p=reader.chains(**cfg)
    except ValueError as e:return dict(**case,refusal=str(e)[:160],error=type(e).__name__)
    raw=reader.verified24(p);dec=keyaudit.decode(raw)
    assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,p['fingering']['assignments'])
    doc=reader.performance(p)
    assert doc['primary']==p['key']==cfg['key'] and all(v['primary']==p['key']for v in doc['events'])
    assert doc['midi']==sha256(raw).hexdigest()
    assert sorted((v['start'],v['stop'],v['pitch'],v['track'])for v in doc['contacts'])==dec[0]
    indices=[3+4*j for j in range(cfg['passes'])]
    ending=[v['kind']for v in doc['contacts']if v['slot']==len(doc['events'])-1 and v['hand']=='R'and
            v['kind']not in ('place','spread','resolution')]
    return dict(**case,raw=doc['midi'],targets=[mark(p,doc,dec,i,degree)for i in indices],
                contacts=len(dec[0]),ending=ending)
def counts(items):
    result=Counter()
    for q in items:
        result['requests']+=1
        if 'refusal'in q:result['refusal']+=1;continue
        result['pass']+=1
        for v in q['targets']:
            result['sites']+=1
            result['local']+=v['local'];result['chord']+=v['chord'];result['carry']+=v['held']==1
            result['third']+=v['new']['third']>0;result['mixed']+=v['new']['other']>0
            result['early']+=v['new']['early']==[True,False]or v['new']['early']==(True,False)
            result['approach']+=bool(v['old']['inside']);result['arrival']+=bool(v['new']['inside'])
    return result
def main(ver,keys,start=0,count=6):
    seal=run.init(ver)
    for k in keys:
        every=[]
        for cfg,degree in sample(k,start,count):
            record=check(cfg,degree)
            every.append(record)
            if not len(every)%12:print(k,len(every),counts(every),flush=True)
        dst=D.parents[1]/'local/round076'
        dst.mkdir(parents=True,exist_ok=True)
        report=dict(source=seal['checkpoint'],records=every,counts=counts(every),
                    script=pan.sha(Path(__file__).read_bytes()),plan=pan.sha((D/'PANEL.md').read_bytes()))
        (dst/f'{ver}-{k}-{start}-{count}.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
