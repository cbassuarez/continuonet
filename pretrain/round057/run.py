"""Crossed duration and selection ablations in the native reader."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,traceback
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
L=ROOT/'local/round057'
sys.path.insert(0,str(D.parent/'round054/behavior'))
import read54 as driver
read=lambda f:json.loads(f.read_bytes())
def digest(path):return sha256(path.read_bytes()).hexdigest()
def panel(test):
    if test=='known':return driver.panel()
    assert test=='fresh' and digest(D/'transfer/panel.json')=='4c5b084f5b436c1ccfcc587628f7c9c8b9bd86b026fa97a525818a3c021cf795'
    return read(D/'transfer/panel.json')
def initialize(arm):
    spec=read(D/'builds.json')[arm]
    p=L.parent/spec['player']
    assert driver.fixed33.pins(p,True)['archive']==spec['pin']
    driver.fixed33.init(p)
    return spec
def trial(job):
    import reader,substitution15,mr09,keyaudit,meter12
    from r029 import join29
    from r044 import back44
    from r055 import guard55
    cfg=job['whole']
    count=2*job['width']+1
    with driver.fixed33.fixed(count):
        r=reader.chains(**cfg)
    data=reader.verified56(r)
    ns,tempo,ppq=dec=keyaudit.decode(data)
    rows=r['fingering']['assignments']
    assert keyaudit.scan(*dec)['passed'] and ppq==960 and driver.check42.keys(rows)==ns
    assert substitution15.verify(*dec,rows) and mr09.verify(r,dec)==r['mr09']['joined']
    doc=reader.performance(r)
    assert len(r['bass'])==count and all(v==750000 for t,v in tempo)
    assert sha256(data).hexdigest()==doc['midi'] and not doc['summary']['physical']['missing'] and not doc['summary']['physical']['unresolved_exact']
    required=join29.sevenths(r,None)
    join29.complete(r,required,rows)
    join29.judge(r,{},None,None)
    support=[[i,required[i]['degree'],*[v/join29.MS for v in guard55.coverage(r,i)]] for i in required]
    marks=sorted(back44.motions(r))
    real=[x for x in marks if back44.physical(r,x)]
    ticks=[t for t,u,m,k in ns if k==2]
    width=1440 if cfg['meter']=='6/8' else 960
    c=Counter(upper=len(ticks),slots=len(r['structure']))
    choices=[]
    for i,(s,line) in enumerate(zip(r['structure'],r['voicelines'],strict=True)):
        t=round(960*s['t'])
        if line.get('prior'):
            rank,m=line['prior']
            assert s['voicing'][rank]==m and any(a==t and n==m and h==2 for a,u,n,h in ns)
            c['binds']+=1
        if not line.get('model_beat') or 'rhythm_forecast' not in line:continue
        c['divided']+=1
        pulse=t//width*width
        if pulse+width>round(960*(s['t']+s['d'])):continue
        info=line.get('pulse57',{})
        if info:assert info['beat']==pulse
        c['complete']+=1
        likely=meter12.NAMES[max(range(10),key=line['rhythm_forecast'].__getitem__)]
        actual=meter12.NAMES[meter12.classify(meter12.positions(ticks,pulse,width))]
        winner=line['model_beat'][0]
        c['matched']+=likely==actual
        c['executed']+=winner==actual
        c['triple_likely']+=likely=='triple'
        c['triple_matched']+=likely==actual=='triple'
        c['triple_available']+=likely=='triple' and 'triple' in info.get('options',[])
        c['window']+=bool(info.get('window'))
        choices.append([i,likely,winner,actual,info.get('window')])
    return dict(notes=ns,clock=tempo,hands=driver.fp(rows),support=support,marks=marks,real=real,
        midi=doc['midi'],choices=choices,counts=c,seed=cfg['seed'],instrument=cfg['instrument'],meter=cfg['meter'])
def main(arm,test):
    jobs=panel(test)
    spec=initialize(arm)
    results=[]
    for j,job in enumerate(jobs):
        try:
            r=trial(job)
        except Exception:
            r=dict(failed=traceback.format_exc(),meter=job['whole']['meter'])
            print(j,r,flush=True)
        results.append(r)
    assert len(results)==24
    path=L/(test+'-'+arm+'.json')
    item=dict(arm=arm,version=spec,test=test,cases=results,config=driver.fp(jobs),script=digest(Path(__file__)))
    path.write_bytes(driver.encode(item))
    print(test,arm,sum((Counter(q['counts']) for q in results if 'counts' in q and q['meter']=='6/8'),Counter()),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
