"""Check the sequence seen from every public cut and compare to batched training."""
import sys,json,copy
from types import SimpleNamespace
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round106')]
from capture110 import run,pan,patch,verify,np,choice,jobs
from history106 import score,seeds,continued
from matrix98 import Examples
import learn98
import pulse98
def test(v):
    archive=run.init(v)['after_sha256']
    import keyaudit,reader
    from r110 import prefix110 as f
    from r029.join29 import state_of
    from r024.ledger24 import fingerprint
    # Check the two public progressions, including the lookahead in each request.
    trials=[];packed=[];checks=0
    for row in (0,1):
        state=None;history=[]
        for j,both in enumerate(seeds):
            c=continued(dict(score,seed=both[row]),state)
            p=reader.chains(**c);verify(p,c)
            join=p['round024']['join29'];state=join['after'];body=state_of(state)
            part=body['physical'];a=body['starts'][-1];end=part['cut']-a
            assert end==16*960 and len(p['bass'])==10
            printed=[(round(t*960),round((t+d)*960),m)for m,t,d,_ in p['bass']]
            keys=[(r['tick']-a,r['end']-a,r['pitch'])for r in part['rows']if r['tick']>=a and r['track']==2]
            clock=keyaudit.clock(part['tempo'])
            cells=[]
            for x in range(0,end,960):
                span=(clock(a+x+960)-clock(a+x))/960000
                cells.append((pulse98.foot(printed,x,960),pulse98.hear(keys,x,960,960*60/span)))
            history+=cells
            compact=body['pulse110']
            expected=history[-32:]
            assert [f.decode(k)for k in compact['words']]==expected
            assert compact['trim']==(j>=2)
            assert compact['meter']==[4,4]and state['digest']==fingerprint(body)
            token=f._context.set(compact)
            try:
                assert f.history([3,4])==([],False)
                assert f.history([4,4])==(compact['words'],compact['trim'])
            finally:f._context.reset(token)
            trials.append(dict(n=len(expected),take=p['round024']['sha256'],played=pan.fp(keys),prefix=pan.fp(compact)))
            packed.append((f'{row}.{j}',str(row),dict(n=4,d=4,cells=cells)))
            # The public history is signed. Check the word bounds even after rebuilding the digest.
            for field,value in [('trim',0),('meter',[5,4]),('words',[False]*4),
                                ('words',[1<<23]*4),('words',[17]*33),('words',[])]:
                broken=copy.deepcopy(state)
                broken['body']['pulse110'][field]=value
                broken['digest']=fingerprint(broken['body'])
                try:state_of(broken)
                except ValueError:checks+=1
                else:raise AssertionError('corrupt pulse accepted')
            altered=copy.deepcopy(state)
            altered['body']['pulse110']['words'][0]^=1
            try:state_of(altered)
            except ValueError:checks+=1
            else:raise AssertionError('unsigned change passed')
            p['round024']['join29']['after']=altered
            try:reader.verified24(p)
            except ValueError:checks+=1
            else:raise AssertionError('modified output passed')
    # Real attack sets in all supported UI meters, both sides of tied and late contacts.
    leaks=0
    for q,(key,c)in enumerate(jobs('common').items()):
        if q%6 or q>=36:continue
        p=reader.chains(**c)
        verify(p,c)
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        clock=keyaudit.clock(tempo)
        lower=[(round(t*960),round((t+d)*960),m)for m,t,d,_ in p['bass']]
        right=[(a,b,m)for a,b,m,h in ns if h==2]
        n,d=p['time_signature'];period,w=f.size((n,d))
        length=round(960*p['length'])
        notes=[dict(a=a,u=b,m=m,hand='R')for a,b,m in right]
        score0=[dict(b=m,on=t,d=duration)for m,t,duration,_ in p['bass']]
        proxy=SimpleNamespace(env=SimpleNamespace(score=score0),kb=SimpleNamespace(notes=notes),tempo15=tempo)
        cells=[]
        for x in range(0,length-w+1,w):
            cell=f.observe(lower,right,clock,w,x)
            if x:
                proxy.a=x
                pred=f.forecast(proxy,(n,d),period,w)
                proxy.kb.notes=[dict(t,u=min(t['u'],x))for t in notes if t['a']<x]
                fresh=f.forecast(proxy,(n,d),period,w)
                proxy.kb.notes=notes
                assert pred[1:]==fresh[1:]and np.array_equal(pred[0],fresh[0])
                leaks+=1
            cells.append(cell)
        packed.append((key,'ground',dict(n=n,d=d,cells=cells)))
    batch=Examples(packed)
    bound={}
    for kind,vectors in (('full',choice()[1]),('byte',f.weights())):
        expected=learn98.law.probabilities(learn98.forward(vectors,batch)[0])
        recorded=[]
        with patch.object(f,'weights',lambda:vectors):
            for label,g,o in packed:
                sig=(o['n'],o['d']);width=f.size(sig)[0]
                for j,(low,up)in enumerate(o['cells']):
                    recorded.append(f.predict(sig,width,o['cells'][:j],low,False))
        delta=np.abs(np.asarray(recorded)-expected)
        assert np.max(delta)<2e-6
        bound[kind]=dict(n=len(recorded),error=float(np.max(delta)))
    out=dict(archive=archive,cuts=trials,rejected=checks,causal=leaks,batched=bound)
    (D.parent/('round'+v)/'causal.json').write_text(json.dumps(out,indent=1)+'\n')
    print(checks,leaks,bound)
if __name__=='__main__':test(sys.argv[1])
