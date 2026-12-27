"""Measure the paid-for motions in native, ordinary readings. Labels alone do not count."""
from collections import Counter
from pathlib import Path
from statistics import median
import json,gzip,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round104')]
from panel104 import run,pan,verify,fresh,read as earlier,save,presets,continued
def development():
    for tag,c in fresh():
        if c['instrument']=='harpsichord' and c['florid']==1:
            yield tag,c
def audit(p,c):
    from r106 import form106 as form
    import reader,keyaudit
    witness=verify(p,c)
    notes,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    ms=lambda a,b:round((clock(b)-clock(a))/960000,4)
    t=p['round024']
    stamp=t.get('performance54',{})
    plan=stamp.get('wanted_roll') or {}
    roll=stamp.get('roll') or {}
    at=lambda j:form.at(p,j)
    started=stamp.get('attempts',[])
    info=dict(seed=p['seed'],midi=witness['midi'],reached=witness['contacts'],
        wanted=plan.get('mode'),played=roll.get('mode'),link=stamp.get('link',{}).get('kind'),
        proposal=plan.get('runs106'),bridge=plan.get('bridge'),sounded=(roll.get('seam')or{}).get('kind'),
        ending=stamp.get('ending',{}).get('mode'),attempts=len(started),issues=dict(Counter(started)),
        bass=len(witness['turns']),history=t.get('variation106',[]))
    if not roll:
        assert not any(v.get('flow54')for v in p['voicelines'])
        return info
    loc=roll.get('section106')
    runs=roll.get('runs106',[[roll['event'],roll['event']+roll['count']]])
    decided={j for a,b in runs for j in range(a,b)}
    trace={s['event']:v['flow54']for s,v in zip(p['structure'],p['voicelines'],strict=True)if v.get('flow54')}
    assert decided==set(trace) and all(x['mode']==roll['mode']for x in trace.values())
    i,k=next((a,b)for a,b in form.statements(p)if a<=min(decided) and b>max(decided))
    if loc is None:loc=[i,k]
    secs=sum(ms(at(a),at(b)) for a,b in runs)
    first,last=loc
    count=0;gaps=[];wide=[];part=[]
    for a,b in runs:
        assert first<=a<b<=last
        leads=[(t,m)for j in range(a,b)for t,m in zip(trace[j]['times'],trace[j]['pitches'],strict=True)]
        keys={(t,m)for t,u,m,h in notes if h==2 and at(a)<=t<at(b)}
        count+=len(keys)
        assert set(leads)<=keys
        span=[ms(t,n)for (t,m),(n,_)in zip(leads,leads[1:])]
        assert min(span)>60 and max(span)<=236.0001 and min(x+y for x,y in zip(span,span[1:]))>=145.9999
        gaps.extend(span)
        wide.append(max(m for t,m in keys)-min(m for t,m in keys))
        part.append([a,b,ms(at(i),at(a)),ms(at(i),at(b)),len(keys)])
    assert count==roll['attacks'] and len(gaps)==roll['groups']-len(runs)
    if 'section106'in roll:
        share=roll['written106']
        assert sum(at(b)-at(a)for a,b in runs)==share and share*5>=(at(last)-at(first))*2
        assert len(decided)>=2 and secs>=2699.99
        assert any(h['first']==i and h['stop']==k and h['played'][1]==round(1000*share/(at(k)-at(i)))for h in info['history'])
    info.update(chosen=loc,runs=part,wide=wide,coverage=round(secs/ms(at(first),at(last)),4),
        total=round(secs/ms(at(i),at(k)),4),seconds=round(secs/1000,3),gaps=gaps,n=count,whole=loc==[i,k],
        notes=len(decided),run=max(b-a for a,b in runs),blocks=roll['joined'])
    return info
def record(v,name='dev'):
    spec=run.init(v)
    import reader
    jobs=list(selection(name));records=[];count=Counter()
    for tag,c in jobs:
        try:p=reader.chains(**c)
        except ValueError as e:item=dict(failed=str(e)[:170]);count['failed']+=1
        else:
            item=audit(p,c)
            count['wanted']+=item['wanted']not in (None,'elide')
            count['roll']+=bool(item['played'])
            count['seam']+=bool(item['sounded'])
        records.append([tag,item])
        if len(records)%16==0 or len(records)==len(jobs):print(v,name,len(records),count,flush=True)
    run.write(L/(v+'-'+name+'.json.gz'),dict(source=spec['after_sha256'],requests=pan.fp(jobs),rows=records))
def selection(name):
    if name=='dev':return development()
    from trials106 import cases
    return cases(name)
def read(v,name='dev'):
    doc=json.loads(gzip.decompress((L/(v+'-'+name+'.json.gz')).read_bytes()))
    assert doc['source']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    jobs=list(selection(name))
    assert pan.fp(jobs)==doc['requests']
    for (tag,c),(z,p) in zip(jobs,doc['rows'],strict=True):
        assert list(tag)==z
        yield tag,c,p
if __name__=='__main__':record(*sys.argv[1:])
