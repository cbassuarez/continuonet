"""Score all sites including mechanical refusals, then open the comparison designs."""
from pathlib import Path
from hashlib import sha256
from statistics import median
import json,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round032'
read=lambda f:json.loads(f.read_bytes())
sha=lambda f:sha256(f.read_bytes()).hexdigest()
STEPS=(40,80,120,160)

def summary(rows,gap):
    observed=[r['metrics'].get(str(gap),r['metrics']['0']) for r in rows]
    matches=sum(str(gap) in r['metrics'] for r in rows)
    effect=[[r['metrics']['0'][j]-o[j] for r,o in zip(rows,observed)] for j in (0,1)]
    def stats(values):
        return dict(min=min(values),median=median(values),max=max(values),better3=sum(v>=3 for v in values),
                    worse3=sum(v<=-3 for v in values),better6=sum(v>=6 for v in values))
    w,b=[stats(v) for v in effect]
    n=len(rows)
    rule=matches>=.85*n and w['median']>=6 and w['better3']>=.8*n and not w['worse3'] and b['median']>0
    return dict(sites=n,eligible=matches,wide=w,low=b,calibration=rule,
        designs={d:dict(n=sum(r['name']==d for r in rows),
                        median=[median(a for a,r in zip(v,rows) if r['name']==d) for v in effect])
                 for d in sorted({r['name'] for r in rows})})


def versus_plain(rows):
    # Descriptive check. Compare within the same reading before aggregation.
    def paired(ms,band):
        diffs=[r['metrics'].get(str(ms),r['metrics']['0'])[band]-r['metrics']['plain'][band] for r in rows]
        return dict(n=len(rows),min=min(diffs),median=median(diffs),max=max(diffs),
                    above=sum(d>0 for d in diffs),within_1dB=sum(abs(d)<=1 for d in diffs))
    return {ms:dict(wide=paired(ms,0),low=paired(ms,1)) for ms in (0,*STEPS)}

def main():
    report=read(HERE/'render.json')
    info=read(HERE/'panel/summary.json')
    panel=read(LOCAL/'panel/panel.json')
    receipt=read(HERE.parent/'round031/receipt.json')['checkpoint']
    assert report['session']==receipt['session']
    assert report['rate']==44100
    assert panel['checkpoint']==receipt['checkpoint']==report['checkpoint']==info['checkpoint']
    assert report['panel']==info['panel']==sha(LOCAL/'panel/panel.json')
    assert report['script']==sha(HERE/'measure.mjs') and report['plan']==sha(HERE/'PLAN.md')
    assert all(sha(ROOT/k)==v for k,v in info['pins'].items())
    data=[]
    for row,test in zip(report['measurements'],panel['cases'],strict=True):
        assert row['id']==test['id']
        assert all(math.isfinite(k) and k< -50 for k in row['replay'])
        assert len(row['metrics'])==1+sum(t['ok'] for t in test['options'])
        assert sorted(int(k) for k in row['metrics'] if k!='plain')==[t['ms'] for t in test['options'] if t['ok']]
        assert all(math.isfinite(x) for v in row['metrics'].values() for x in v)
        data.append(dict(row,**{k:test[k] for k in ('split','seed','name','event')}))
    dev=[r for r in data if r['split']=='dev']
    counts={ms:summary(dev,ms) for ms in STEPS}
    fixed=next((ms for ms,v in counts.items() if v['calibration']),None)
    print('development',len(dev),'selected',fixed)
    for k,v in counts.items():
        print(k,v['eligible'],v['wide'],v['low'])
    evaluation=[r for r in data if r['split']=='eval']
    assert len(data)==len(dev)+len(evaluation)==70 and len(dev)==49
    controls=[r for r in evaluation if r['seed']==71102 and r['name'] in ('flank-major','flank-minor')]
    assert len(controls)==2 and len({r['name'] for r in controls})==2
    out=dict(checkpoint=receipt['checkpoint'],session=receipt['session'],panel=info['panel'],
             render=sha(HERE/'render.json'),script=sha(HERE/'score.py'),plan=report['plan'],
             maximum_replay_dB=max(max(r['replay']) for r in data),development=counts,selected=fixed,
             reference={s:{arm:[median(r['metrics'][arm][j] for r in data if r['split']==s) for j in (0,1)]
                           for arm in ('plain','0')} for s in ('dev','eval')},
             controls={r['name']:r['metrics'] for r in controls},
             descriptive_vs_plain=dict(dev=versus_plain(dev),eval=versus_plain(evaluation)))
    if fixed is not None:
        check=summary(evaluation,fixed)
        contrast=lambda r,j:r['metrics']['0'][j]-r['metrics'].get(str(fixed),r['metrics']['0'])[j]
        success=all(contrast(r,j)>=3 for r in controls for j in (0,1))
        out.update(transfer=check,passed=success and not any(check[k]['worse3'] for k in ('wide','low')))
    else:
        out.update(passed=False,transfer=None)
    print('held comparison',out['transfer'],'passed',out['passed'])
    print('controls',out['controls'])
    (HERE/'results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
