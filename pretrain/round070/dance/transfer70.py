"""Score the frozen development predictors on other keyboard movements. No extracted pitches saved."""
import json,sys,math
from pathlib import Path
from collections import defaultdict,Counter
from fractions import Fraction as Q
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import numpy as np
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(D))
import fit70 as f
import observe70 as a
from copy70 import identity
sys.path.insert(0,str(PRE/'round026/banks'))
import scores as b
assert Path(b.__file__).resolve()==PRE/'round026/banks/scores.py'
ARMS=('recent','displaced','matched')
def predictors(meter):
    groups=[[r for r in v['observations']if r['gap']==4] for k,v in f.load().items()
            if v['panel']=='keys'and v['meter']==meter]
    groups=[v for v in groups if v]
    assert len(groups)==7
    rows=sum(groups,[])
    weights=np.array([1/len(g)/len(groups)for g in groups for r in g])
    y=np.array([r['target'][1]>0 for r in rows],float)
    return {arm:f.fit(design(rows,arm),y,weights)for arm in ARMS}
def design(rows,arm):
    return np.array([f.features(r,0,arm) for r in rows],float)
def extract(z,name):
    root=z.namelist()[0]
    measures,notes=[b.table(z,root+what+'/'+name+'.'+what+'.tsv')for what in ('measures','notes')]
    if {n['staff']for n in notes}!={'1','2'}:return
    segments=dict(b.segments(measures))
    score=root+'reviewed/'+name+'_reviewed.mscx'
    if score not in z.namelist():score=root+'MS3/'+name+'.mscx'
    staves=ET.fromstring(z.read(score)).findall('./Score/Staff')
    assert len(staves)==2
    unclear=set()
    for staff in staves:
        for mc,bar in enumerate(staff.findall('Measure'),1):
            if (any(int(el.text)for el in bar.findall('.//staffMove'))or
                    bar.find(".//visible[.='0']") is not None):
                unclear.add(mc)
    voices=defaultdict(list)
    for n in notes:
        if n.get('gracenote'):continue
        mc=int(n['mc'])
        t=4*Q(n['mc_onset'])
        duration=4*Q(n['duration'])
        assert n['tied']in ('','0','1','-1')
        if t<0 or duration<=0:unclear.add(mc)
        voices[int(n['staff']),mc].append((t,t+duration,int(n['midi']),n['tied']in ('','1')))
    portion=[];prior=None
    for m in measures:
        mc=int(m['mc'])
        sig=m['timesig']
        group=segments[mc]
        valid=(sig in ('3/4','6/8') and mc not in unclear and Q(m['act_dur'])==Q(sig)
               and not Q(m['mc_offset'])and m['quarterbeats'] and not m.get('volta'))
        parts=[(sig,voices[staff,mc],None,False)for staff in (1,2)]
        if valid and any(u>4*Q(sig)for s,ns,c,d in parts for t,u,k,h in ns):valid=False
        if not valid or prior!=group:
            if portion:yield portion
            portion=[]
        if valid:portion.append(parts)
        prior=group
    if portion:yield portion
def scan(portion):
    meter=portion[0][0][0]
    bars=[a.bar(top,low,meter) for top,low in portion]
    assert all(bars)
    seen=a.scan(bars,meter)
    rows=[]
    for r in seen['observations']:
        if r['gap']!=4:continue
        i=r['bar'];j=r['beat'];k=i-r['lag']
        old,new=[identity([v[0]for v in portion[x:x+2]]) for x in (k,i)]
        earlier=[v for b in bars[max(0,k-2):k]for v in b['upper']]+bars[k]['upper'][:j]
        count=sum(bool(p[1])==bool(q[1])for p,q in zip(earlier[-3:],r['recent']))if len(earlier)>=3 else -1
        rows.append(dict(r,changed=old['literal']!=new['literal'],shape=old['shape']!=new['shape'],
                     firstRhythm=old['first']!=new['first'],agree=count))
    return rows
def inventory():
    items=defaultdict(list);sources={}
    for item,read in b.dcml(sources):
        family=item['source']
        if family in ('handel_keyboard','bach_en_fr_suites'):continue
        items[family].append(item['file'])
    out={}
    for family,names in items.items():
        rows=0
        info=sources[family]
        with ZipFile(b.ROOT/info['location']) as z:
            for name in names:
                key=family+'/'+name
                body=out[key]=dict(composer=family,meters={},bars=Counter())
                for portion in extract(z,name):
                    meter=portion[0][0][0]
                    body['bars'][meter]+=len(portion)
                    if len(portion)<6:continue
                    result=scan(portion)
                    if result:
                        body['meters'].setdefault(meter,[]).extend(result)
                        rows+=len(result)
        print(family,len(names),rows,flush=True)
    return out,{k:sources[k]for k in items}
def summaries(rows,coefs):
    if not rows:return
    y=np.array([r['target'][1]>0 for r in rows],float)
    logits={arm:design(rows,arm)@coef for arm,coef in coefs.items()}
    # A finite score for a fixed 90 percent recall policy.
    logits['copy90']=np.log(9)*np.array([1 if r['former'][1] else -1 for r in rows])
    return dict(pulses=len(rows),inside=int(y.sum()),scores={k:f.evaluate(x,y)for k,x in logits.items()})
def mean(items):
    arms=(*ARMS,'copy90')
    metrics={k:np.mean([v['scores'][k]for v in items],axis=0).tolist()for k in arms}
    wins={k:(np.array([v['scores'][k]for v in items])>np.array([v['scores']['matched']for v in items])+1.e-9).sum(axis=0).tolist()
          for k in ('recent','displaced')}
    return dict(sources=len(items),pulses=sum(r['pulses']for r in items),scores=metrics,wins=wins)
def test(data,meter,coefs):
    filters=dict(all=lambda r:True,events=lambda r:r['events']>=16,
        changed=lambda r:r['changed'],shape=lambda r:r['shape'],rhythm=lambda r:r['firstRhythm'],
        exact=lambda r:r['exact'],transposed=lambda r:not r['exact'],first=lambda r:r['beat']==0,
        different=lambda r:0<=r['agree']<3,**{'agree'+str(j):lambda r,j=j:r['agree']==j for j in range(4)})
    results={}
    for panel,allowed in filters.items():
        readings=defaultdict(dict)
        for k,d in data.items():
            rows=[r for r in d['meters'].get(meter,[]) if allowed(r)]
            if rows:readings[d['composer']][k]=summaries(rows,coefs)
        if not readings:continue
        movements={k:mean(list(v.values())) for k,v in readings.items()}
        group=mean(list(movements.values()))
        flat=mean([j for v in readings.values()for j in v.values()])
        results[panel]=dict(composers=group,works=flat,groups=movements)
        if panel=='all':results[panel]['movements']=readings
        print(meter,panel,group['sources'],flat['sources'],flat['pulses'],*[round(v[0],4)for v in group['scores'].values()],
              list(group['wins'].values()),flush=True)
    return results
def run():
    weights={v:predictors(v)for v in ('3/4','6/8')}
    frozen={meter:f.sha(D/'results.json')for meter in weights}
    data,sources=inventory()
    res={meter:test(data,meter,c)for meter,c in weights.items()}
    a.o.save(a.L/'transfer.json',data)
    pins={path:f.sha(PRE/path)for path in ('round070/dance/TRANSFER.md','round070/dance/transfer70.py',
        'round070/dance/copies.json','round026/banks/scores.py','specials/left/extract.py')}
    params={m:{arm:c.tolist()for arm,c in co.items()}for m,co in weights.items()}
    a.o.save(D/'transfer.json',dict(pins=pins,source=sources,records=f.sha(a.L/'transfer.json'),fits=frozen,
                params=params,meters=res,inspected=len(data)))
if __name__=='__main__':run()
