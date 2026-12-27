"""Check three facts independently. The clock, the key reset and the written seventh."""
import sys,json
from pathlib import Path
from collections import Counter
from statistics import median
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel69 import get,jobs,pan,earlier,L,spec,transfer68
from motion.audit import clock,start,delta
from check69 import detect,marks

def trials():
    for name in transfer68.T:
        for i,c in enumerate(next(q for j,a,q in jobs(name)if j==idx)for idx in [0,1]):
            for bpm in (60,67,73,82,96):
                yield 'seventh',name,i,dict(c,seed=6830020,bpm=bpm)
    cfg=next(q for i,arm,q in jobs('ordinary')if i==4 and arm=='622013')
    for bpm in [60,64,67,69,71,72,73,74,75,77,80,84,87,91,95,100]:
        yield 'flow','Cm',0,dict(cfg,bpm=bpm)

def capture(v):
    earlier.init(v)
    rows=[]
    for j,(_,_,_,cfg)in enumerate(trials()):
        result=pan.capture(cfg)
        if 'error'in result:print('declined',j,result,flush=True)
        rows.append(result)
        if len(rows)%8==0:print(v,len(rows),flush=True)
    payload=dict(archive=spec(v)['after_sha256'],cases=pan.fp(list(trials())),rows=rows)
    earlier.write(L/('vary-'+v+'.json.gz'),payload)

def compare():
    import gzip
    def rows(v):
        raw=json.loads(gzip.decompress((L/('vary-'+v+'.json.gz')).read_bytes()))
        assert raw['archive']==spec(v)['after_sha256']and raw['cases']==pan.fp(list(trials()))
        return raw['rows']
    results=[]
    counts=Counter()
    for (k,key,i,cfg),a,b in zip(trials(),rows('068'),rows('069'),strict=True):
        info=dict(key=key,quality='v'if i else'V',bpm=cfg['bpm'],case=k)
        results.append(info);counts[k]+=1
        if 'error'in a or 'error'in b:
            assert a==b
            info.update(a);counts['unplayed']+=1
            continue
        d=delta(a,b)
        issues=[tag for tag in ('bass','registration','left','lost_motion','lost_prior','lost_support')if d[tag]]
        info.update(source=a['raw'],midi=b['raw'],issues=issues,warnings=b['issues'])
        if issues:counts['conflicts']+=1
        (idx,(q,x,y)),=a['support'].items()
        _,t,u=b['support'][idx]
        assert q==info['quality']==b['support'][idx][0]
        info.update(prior=[x,y],now=[t,u])
        if x<80:counts['short']+=1
        if x<80<=t:counts['gain']+=1
        if a['raw']!=b['raw']:counts['changed']+=1
        if marks(b):
            rec,=detect(b)
            info['brush']=rec
            counts['reversals']+=1
    result=dict(archive=spec('069')['after_sha256'],tests=results,counts=counts)
    (D/'span.json').write_text(json.dumps(result,indent=1)+'\n')
    print(counts)
    for v in results:
        if v.get('brush'):print(v['case'],v['bpm'],v['brush']['pattern'],v['brush']['gaps'])
if __name__=='__main__':
    if len(sys.argv)>1:capture(sys.argv[1])
    else:compare()
