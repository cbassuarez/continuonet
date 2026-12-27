"""Recompute which pulses were remembered from the output pitches and the printed low part."""
import sys,json
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel70 import *
UNIT=960
BAR=3*UNIT
law=json.loads((D.parent/'phrase70.json').read_bytes())

def pulse(ns,at):
    hits=[]
    for n in sorted({t for t,u,m,h in ns if h==2 and at<=t<at+UNIT}):
        if not hits or n-hits[-1]>=110:hits.append(n)
    inside=sum(n-at>119 for n in hits)
    # 120 ticks falls at 1.5 bins and rounds to 2.
    return [int(any(n-at<120 for n in hits)),int(inside>0),int(inside>1),
            int(any(h==2 and t<at<u for t,u,m,h in ns))]

def evidence(r,index,c,prior=None):
    ns=pan.keys(r['rows'])
    slots=r['slots']
    bass=[(start(s),round(s['d']*UNIT),s['b'])for s in slots if not s['part']]
    if prior:
        cut=prior['hand']['body']['physical']['cut']
        heard=[(v['tick']-cut,v['end']-cut,v['pitch'],v['track'])for v in prior['hand']['body']['physical']['rows']]
        ns=heard+ns
        bass=[(start(s)-cut,round(s['d']*UNIT),s['b']) for s in prior['slots']if not s['part']and start(s)<cut]+bass
    now=c['at'];ref=c['reference']
    first=now-now%BAR;former=ref-ref%BAR
    assert now==start(slots[index])and now%UNIT==0 and ref%BAR==now%BAR and now-ref>=4*BAR
    assert c['external']==(ref<0)
    def shape(s):
        line=[(a-s,d,m)for a,d,m in bass if s<=a<s+2*BAR]
        assert sum(v for t,v,m in line)==2*BAR and len({m for t,v,m in line})>=2
        root=line[0][2]
        return root,[(t,d,m-root)for t,d,m in line]
    (prev,left),(current,right)=map(shape,(former,first))
    assert left==right
    span=sum(former<=t<first for t,d,m in bass)
    assert span==c['events']
    for t,d,m in bass:
        if former<=t<now:assert any(a==t and h==0 and m==pitch for a,b,pitch,h in ns)
    x=[1,now-first==UNIT,now-first==2*UNIT,True,any(now<t<now+UNIT for t,d,m in bass),
       now-ref>=8*BAR,span>=8,prev==current]
    for x0 in (now-3*UNIT,now-2*UNIT,now-UNIT,ref):x.extend(pulse(ns,x0))
    v=c['input']
    difference=[i for i,(a,b)in enumerate(zip(x,v,strict=True))if a!=b]
    value=sum(a*b for a,b in zip(v,law['weights'],strict=True))*law['scale']
    assert value==c['delta']
    return difference
def movement(a,b):
    ns,ms=[pan.keys(s['rows'])for s in (a,b)]
    changed=[r for r in sorted(set(ns)^set(ms))if r[3]==2]
    return min([r[0]for r in changed],default=None)
def test(v,name,read=jobs):
    leads=Counter();counts=Counter();report=[]
    for (tag,cfg),a,b in zip(read(name),get('069',name,read),get(v,name,read),strict=True):
        counts['calls']+=1
        if a.get('error')or b.get('error'):
            counts['oldDecline']+=bool(a.get('error'))
            counts['decline']+=bool(b.get('error'))
            if a!=b:report.append(dict(id=tag,errors=[a.get('reason'),b.get('reason')]))
            continue
        warn=a['issues']!=b['issues'];counts['warnings']+=bool(b['issues'])
        if warn:counts['warningsChanged']+=1
        marked=hits(b)
        bad={str(i):problem for i,c in marked.items()if (problem:=evidence(b,i,c))}
        counts['wrong']+=len(bad);counts['heard']+=len(marked);counts['reads']+=bool(marked)
        d=delta(a,b)
        rows=[]
        for i,x in marked.items():
            info=a['info'][i];new=b['info'][i]
            t=x['at']
            labels=[t.get('subdivision')for t in (info,new)]
            motions=[pulse(pan.keys(v['rows']),t)for v in (a,b)]
            switch=motions[0][1]!=motions[1][1]
            rows.append(dict(slot=i,beats=t/960,prior=x['reference']/960,earlier=x['input'][-4:],                             lag=x['events'],delta=x['delta'],labels=labels,activity=motions))
            if switch:
                key='recall' if motions[1][1]==x['input'][-3]else 'leave'
                counts[key]+=1
            if labels[0]!=labels[1]:leads['-'.join(str(k)for k in labels)]+=1
        if a['raw']!=b['raw']:
            counts['changed']+=1
            first=movement(a,b)
            pivot=min((r['beats']for r in rows if r['labels'][0]!=r['labels'][1]),default=None)
            if not marked:counts['unexplained']+=1
            if first is not None and pivot is not None and first<960*pivot:counts['prefix']+=1
            for k in ('bass','left','registration','lost_motion','lost_prior','lost_support'):
                if d[k]:counts[k]+=1
            for k in ('roll','ending','link'):
                if bool(a['trace'].get(k))!=bool(b['trace'].get(k)):counts[k]+=1
        else:first=pivot=None
        if a['raw']!=b['raw']or bad or warn or a['issues']or b['issues']:
            report.append(dict(id=tag,changes=d,first=first,pivot=pivot,warnings=[a['issues'],b['issues']],bad=bad,rows=rows))
    print(name,dict((k,v)for k,v in counts.items()if v),leads,flush=True)
    return dict(counts=counts,changes=report,switches=leads)
def main(v):
    results={name:test(v,name)for name in sys.argv[2:]or ('eight','sixteen','shift','other')}
    if len(results)==4:
        info=dict(archive=spec(v)['after_sha256'],panels=results,reader=spec(v)['checkpoint'])
        (D/'probes.json').write_text(json.dumps(info,indent=1)+'\n')
if __name__=='__main__':main(sys.argv[1])
