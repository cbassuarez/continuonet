"""Change only the two precision representations in the same reader, off line."""
import json,sys,time,math
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch71 import batch,read,earlier,pan,capture,hits,spec,OUT,delta
from transfer71 import GROUPS,cases
from law71 import t,f,sigmoid
from audit71 import MATCH,RECENT,kept
from proof71 import pulse
def corpus():
    return {k:dict(composer=v['composer'],r=[r for r in v['observations']if r['gap']==4])
            for k,v in f.load().items() if v['panel']=='keys' and v['meter']=='3/4'}
def representation(coef,b):
    return tuple(t.quantize(coef[key],b)if b else dict(scale=1.,weights=coef[key].tolist())
             for key in ('recent','delta'))
def bank():
    data=corpus()
    coef=t.params(data,list(data))
    ret={b:representation(coef,b) for b in (0,4,8)}
    for q8,actual in zip(ret[8],(RECENT,MATCH)):
        assert q8=={k:actual[k] for k in q8}
    return ret
def parameters(m):
    pair=tuple((v['scale'],tuple(v['weights']))for v in m)
    return pair
@contextmanager
def fixed(m):
    from r071 import chance71,motif70
    (s,u),(t,v)=parameters(m)
    with patch.object(chance71,'recent',lambda:(s,u)),patch.object(motif70,'weights',lambda:(t,v)):
        yield
def mode(bits,models):return f'prec-{bits}-'+pan.fp(models[bits])[:10]
def play(names):
    models=bank()
    earlier.init('071')
    for name in names:
        for bits in (0,4):
            with fixed(models[bits]):batch('071',name,cases,mode(bits,models))
def score(m,x):
    u,v=m
    z=u['scale']*sum(a*b for a,b in zip(x[:20],u['weights'],strict=True))
    delta=v['scale']*sum(a*b for a,b in zip(x,v['weights'],strict=True))
    return (1/(1+math.exp(-z)),1/(1+math.exp(-(z+delta))))
def mark(site,model):
    p,q=score(model,site['input'])
    rank=site['rank']
    target=p*rank if site['activity'][1]else p+rank*(1-p)
    return int(target<q)
def calibration():
    data=corpus()
    def aggregate(alone):
        total={}
        for b in ('recent',0,4,8):
            bins=np.zeros((10,3));loss=[];ys=[];ps=[]
            for key,work in data.items():
                co=t.params(data,[k for k,v in data.items()if k!=key and (alone or v['composer']!=work['composer'])])
                rows=work['r']
                y=np.array([int(v['target'][1]>0)for v in rows],float)
                x=t.design(rows,'recent')@co['recent']
                if b!='recent':
                    w,u=representation(co,b)
                    x=t.design(rows,'recent')@w['weights']*w['scale']+t.design(rows,'matched')@u['weights']*u['scale']
                p=sigmoid(x)
                ys.append(float(y.mean()));ps.append(float(p.mean()));loss.append(f.evaluate(x,y))
                for j in range(10):
                    ok=(np.floor(10*p)==j)
                    bins[j]+=np.array([ok.sum(),sum(y[ok]),sum(p[ok])])/(len(data)*len(y))
            assert abs(sum(bins[:,0])-1)<1e-12
            total[str(b)]=dict(error=float(np.abs(bins[:,1]-bins[:,2]).sum()),
                    forecast=float(np.mean(ps)),observed=float(np.mean(ys)),scores=np.mean(loss,0).tolist(),bins=bins.tolist())
        return total
    return {k:aggregate(k=='work')for k in ('work','composer')}
def compare(names):
    models=bank();results={};diffs=[]
    for name in names:
        versions={bits:read('071',name,cases,None if bits==8 else mode(bits,models)) for bits in models}
        results[name]=row={str(b):dict(calls=0,noSolution=0,reads=0,changed=0,wishes=0,
                        disagreed=0,choiceChanged=0,soundChanged=0,invited=0,inputs=0)for b in (4,8)}
        for j,(seed,cfg)in enumerate(cases(name)):
            fp=versions[0][j]
            if fp.get('error'):
                for b in (4,8):
                    assert fp.get('reason')==versions[b][j].get('reason')
                    row[str(b)]['noSolution']+=1
                continue
            ranks=hits(fp)
            if fp['response']:ranks[fp['response']['slot']]=fp['response']['site']
            for bits in (4,8):
                r=versions[bits][j]
                q=row[str(bits)];q['calls']+=1
                assert not r.get('error')and r['issues']==fp['issues']
                q['reads']+=bool(ranks)
                # Identical inputs for precision comparison. Include only through the first decision.
                for i,site in ranks.items():
                    if fp['response'] and i>fp['response']['slot']:continue
                    q['inputs']+=1
                    assert mark(site,models[0])==site['goal']
                    q['disagreed']+=mark(site,models[bits])!=site['goal']
                    q['wishes']+=site['goal']!=site['activity'][1]
                def intention(v):
                    ans=v.get('response')
                    if ans:return (ans['slot'],ans['goal'],ans['status'])
                q['choiceChanged']+=intention(fp)!=intention(r)
                q['invited']+=bool(r['response'])
                q['changed']+=bool(r['response'] and r['response']['status']=='played')
                if r['raw']==fp['raw']:
                    assert r['rows']==fp['rows'];continue
                q['soundChanged']+=1
                check=delta(fp,r)
                assert not any(v for k,v in check.items()if k not in ('hands','midi')),check
                first=min(s['response']['site']['at']for s in (fp,r)if s['response'] and s['response']['status']=='played')
                assert kept(fp,first)==kept(r,first)and r['slots']==fp['slots']
                for k in ('link','roll','ending'):assert fp['trace'].get(k)==r['trace'].get(k)
                # Check literal pitch, time and finger at the half cadence and final tonic.
                bar=round(960*r['slots'][-3]['t'])
                def finish(a):return [v for v in a['rows']if v['end']>bar]
                diffs.append(dict(group=name,seed=seed,bits=bits,fp=intention(fp),quant=intention(r),
                   first=first,arrivalSame=finish(fp)==finish(r),hashes=[fp['raw'],r['raw']]))
        print(name,[(k,v['disagreed'],v['choiceChanged'],v['soundChanged'])for k,v in row.items()],flush=True)
    if tuple(names)!=GROUPS:return
    output=dict(archive=spec('071')['after_sha256'],panel=results,audible=diffs,calibration=calibration(),
                modes={str(k):mode(k,models)for k in models})
    summary={b:{k:sum(r[b][k]for r in results.values())for k in v}for b,v in row.items()}
    output['totals']=summary
    print(summary,flush=True)
    (HERE/'precision.json').write_text(json.dumps(output,indent=1)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='compare':compare(sys.argv[2:]or GROUPS)
    elif sys.argv[1]=='check':
        print([mode(k,bank())for k in (0,4,8)])
        print({k:(v['error'],v['scores'])for k,v in calibration()['work'].items()})
    else:play(sys.argv[1:])
