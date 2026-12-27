"""Verify the completed figure, the held contact and the freedom of the other fingers."""
from pathlib import Path
from collections import Counter
import sys,time
F=Path(__file__).resolve().parent
sys.path[:0]=[str(F.parent/'round106')]
from sections106 import *
import sections106

def inspect(p,c):
    import keyaudit,reader
    from r106 import form106 as form
    doc=audit(p,c)
    t=p['round024'];w=t.get('performance54',{})
    notes,tempo,_=keyaudit.decode(reader.verified24(p))
    heard={(a,m):b for a,b,m,h in notes if h==2}
    fingers={(r['tick'],r['pitch']):r for r in p['fingering']['assignments']if r['track']==2}
    clock=keyaudit.clock(tempo)
    ms=lambda a,b:round((clock(b)-clock(a))/960000,4)
    flow=w.get('roll')
    slots=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        r=v.get('inside107')
        if not r:continue
        case=next(z for z in w['inside107']if z['slot']==i)
        a,b=r['start'],r['stop']
        assert s['event']==r['event']==case['event'] and flow['mode']==r['mode']
        assert not v.get('flow54') and all(not x<=s['event']<y for x,y in flow['runs106'])
        seq=r['steps']
        assert len(seq)==case['attacks'] and seq[0][0]==case['first']and seq[-1][0]==case['last']
        gaps=[ms(x,y)for (x,m),(y,n)in zip(seq,seq[1:])]
        assert min(gaps)>60 and min(x+y for x,y in zip(gaps,gaps[1:]))>=146
        assert all(a<x<b and m not in r['fixed']and m%12 in s['pcs']and (x,m)in heard for x,m in seq)
        for x,y,m in r['original']:
            onsets=[t for t,q in seq if q==m]
            assert x<heard[x,m]<onsets[0] and heard[onsets[-1],m]>=y
            assert ms(heard[x,m],onsets[0])>=49 and ms(x,onsets[0])>=146
        locked=[]
        for m in r['fixed']:
            spans=[(x,y)for (x,q),y in heard.items() if m==q and x<=a and y>=b]
            if spans:
                (x,y),=spans
                held=fingers[x,m]
                locked.append([m,x,y,held['finger'],bool(held.get('exchange'))])
        slots.append(dict(i=i,j=s['event'],n=len(seq),gaps=gaps,ms=ms(seq[0][0],seq[-1][0]),
            held=locked,original=r['original'],start=seq[0][0],stop=seq[-1][0],contacts=pan.fp(seq)))
    assert len(slots)==len(w.get('inside107',[]))
    for h in t.get('variation106',[]):
        totals=Counter()
        for n in p['actions']:
            i=n['i']
            if (p['voicelines'][i].get('type')=='diminution'and n['kind'].startswith('diminution-')
                    and h['first']<=p['structure'][i]['event']<h['stop']and n['hand']=='R'
                    and (round(n['on']*960),n['m'])in heard):
                totals[i]+=1
        counted=sum(p['structure'][i]['d']for i,x in totals.items()if x>=2)
        span=(form.at(p,h['stop'])-form.at(p,h['first']))/960
        assert round(counted*1000/span)==h['played'][2]
    doc.update(around=slots)
    return doc
def execute(v,group):
    spec=run.init(v);import reader
    jobs=list(selection(group))
    out=[];tr=Counter()
    for i,(tag,c)in enumerate(jobs):
        start=time.perf_counter()
        p=reader.chains(**c)
        elapsed=time.perf_counter()-start
        row=inspect(p,c)
        out.append([tag,row])
        tr['roll']+=bool(row['played']);tr['inside']+=len(row['around']);tr['failures']+=row['attempts']
        if elapsed>6 or i%16==15 or i+1==len(jobs):print(v,group,i+1,c['seed'],round(elapsed,2),tr,flush=True)
    run.write(L/(v+'-'+group+'.json.gz'),dict(source=spec['after_sha256'],requests=pan.fp(jobs),rows=out))
def report(v):
    from summary106 import report
    report(v)
    path=F.parent/('round'+v)
    doc={}
    for group in ('dev','fresh','draw','off'):
        orig=list(read('106',group))
        rows=list(read(v,group))
        around=[r for t,c,x in rows for r in x['around']]
        stats=dict(places=len(around),passages=sum(bool(x['around'])for t,c,x in rows),held=sum(bool(r['held'])for r in around),
            extra=sum(r['n']for r in around),ms=round(sum(r['ms']for r in around),2),
            constraints=Counter(),affected=[],selected=[])
        for (tag,c,o),(z,request,x)in zip(orig,rows,strict=True):
            assert tag==z and request==c
            if x['around']:stats['selected'].append([tag,c['seed'],[s['n']for s in x['around']]])
            if x['midi']==o['midi']:stats['constraints']['identical']+=1
            else:
                assert x['proposal'] or o['proposal']
                stats['affected'].append([tag,c['seed'],o['played'],x['played']])
                stats['constraints']['changed']+=1
            if o['played']:stats['constraints']['retained'if x['played']else 'lost']+=1
            elif x['played']:stats['constraints']['new']+=1
        assert group!='off' or not stats['affected']
        doc[group]=stats
        print(group,{k:q for k,q in stats.items()if type(q)is not list})
    save(path/'hands.json',doc)
if __name__=='__main__':
    if len(sys.argv)==2:report(sys.argv[1])
    else:execute(*sys.argv[1:])
