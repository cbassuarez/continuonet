"""No refitting. Compare two fixed clocks on independent artist groups."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from magna import src
from fit import HERE,OUT,library,describe,mean

def evaluate():
    raw=(HERE/'fit.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='1ff23a12cf62e27d8c31c773c9bd1b0ef78667ee1fa9aebd04dd038485c8037a'
    fit=json.loads(raw)
    perf={k:v['player'] for k,v in src.items()}
    musical=set(('Colin Booth','Kathleen McIntosh','Katherine Shao','Janine Johnson'))
    library.update({k:json.loads((OUT/(k+'.json')).read_bytes()) for k in src})
    assert len(src)==len({library[k]['meta']['sha256'] for k in src})==505
    assert all(library[k]['meta']['sha256']==src[k]['sha256']for k in src)
    groups=dict(all=list(src),primary=[k for k in src if perf[k] not in musical],
                companion=[k for k in src if perf[k] in musical])
    by={a:[k for k in src if perf[k]==a] for a in sorted(set(perf.values()))}
    def test(keys,strict=False,clock='bright',precision='byte',multi=False):
        if multi:
            passages=[[s[clock]for s in library[k]['accepted'] if s['sweeps']>1] for k in keys]
            values=[np.mean(q,axis=0) for q in passages if q]
            if not values:return None
            a=np.mean(values,axis=0)
        else:a=mean(keys,strict,clock)
        if a is None:return None
        def weights(model):
            v=fit['models'][model]
            return v['float'] if precision=='full' else np.array(v['byte'])*v['scale']
        center=weights('pooled')[0]
        def loss(intercept,slope=0):
            r=np.array([intercept,slope,-slope*center,0,0,0,-1])
            return round(float(r@a@r),8)
        old,new=loss(center),loss(*weights('pace'))
        return dict(pooled=old,pace=new,win=new<old)
    info={name:dict(summary=describe(keys),byte=test(keys),full=test(keys,precision='full'),
                strict=test(keys,True),harmonic=test(keys,clock='harmonic'),multi=test(keys,multi=True))
          for name,keys in {**groups,**by}.items()}
    vals=info['primary']['summary']
    wins=[info[name]['byte']['win']for name in by if info[name]['byte']]
    leave={name:test([k for k in src if perf[k]!=name])for name in by}
    criteria=dict(sample=vals['passages']>=25 and sum(bool(info[name]['byte'])for name in by if name not in musical)>=3,
         both=all((info[g]['byte'] or {}).get('win',False) for g in ('primary','companion')),
         checks=all((info['all'][k] or {}).get('win',False)for k in ('strict','harmonic','multi','full')),
         majority=sum(wins)>len(wins)/2,leave=all(v['win'] for v in leave.values()))
    passed=all(criteria.values())
    cases={k:{**library[k]['meta'],'accepted':[{a:b for a,b in s.items() if a not in ('bright','harmonic')}
            for s in library[k]['accepted']]}for k in src if library[k]['accepted']}
    longest=sorted([[round(s['seconds'][1]-s['seconds'][0],3),k,s['seconds'],s['sweeps']]for k,v in cases.items()for s in v['accepted']],reverse=True)
    out=dict(checks=criteria,pace=passed,tests=info,leaveOut=leave,longest=longest[:10],sources=cases)
    (HERE/'replication.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
    model=fit['brisk'].copy()
    if passed:
        w=fit['models']['pace']
        model.update(paceByte=w['byte'],paceScale=w['scale'])
    # A register target for a separate engineering experiment. Treat both
    # pitches together as an acoustic span, never as a simultaneous reach.
    spans=[d for k in fit['groups']['train'] for s in fit['sources'][k]['accepted'] for d in s['spans']]
    model.update(spanQuartiles=np.percentile(spans,[25,50,75]).tolist())
    (HERE/'motor.json').write_text(json.dumps(model,indent=1)+'\n')
    print(criteria,model)
    for n,g in info.items():print(n,g['summary']['passages'],g['summary']['kept'],g['summary']['pairedMovements'],g['byte'])
    print(info['all'],longest[:4])
if __name__=='__main__':evaluate()
