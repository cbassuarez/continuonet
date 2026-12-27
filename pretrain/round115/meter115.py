"""Check the full written and performed clocks, including a pulse split by the repeat."""
from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from takes115 import scores,run,verify,save,continued,adapter

def notation():
    import decisions,figures
    from r106 import form106
    from r113 import passage113
    from r115 import upbeat115
    import memory8,meter12,rhythm,numpy as np
    layouts=parts=0
    for n,d in [(2,2),(3,2),(2,4),(3,4),(4,4),(6,4),(3,8),(6,8),(9,8),(12,8)]:
        bar=n*4/d
        for j in range(1,int(bar*4)):
            lead=j/4;phase=bar-lead
            text=f"G2:6-5*{lead} | C3*{bar} | F3*{bar} | G2*{phase}"
            raw=text.replace(' | ',' ')
            score,sl,attacks,markers,line=decisions.written(text,'C',bar,None,3,f"G2:6-5*{lead} C3*{bar}")
            assert len(attacks)==14 and len(sl)==18 and len(markers)==3
            assert [s.beat for s in sl]==[phase,(phase+lead/2)%bar,0,0,0]*3+[phase,(phase+lead/2)%bar,0]
            assert [x['accent'] for x in attacks]==[0,1,1,1]*3+[0,1]
            assert all(s.beat==(s.t+phase)%bar for s in sl)
            assert sum(x['d'] for x in attacks)==10*bar+lead
            assert line.count('|')==10
            e=NS(tag={'time_signature':[n,d],'meter':bar},meter=bar,sl=sl,cycles=3,score=attacks,qlen=bar*3)
            data=passage113.shape(e)
            ident=lambda a:form106.identity(data,a,a+4,form106.words(data))
            start=ident(0)
            assert start==ident(4)==ident(8)
            edges=upbeat115.edges(e,memory8.cuts)
            assert edges==[0.,lead,lead+bar,lead+2*bar,3*bar]
            listener=meter12.Listener(e)
            for s in sl[:15]:
                listener.begin(s)
                t=round(s.t*960);end=round((s.t+s.d)*960)
                for x,_,pos in listener.add([t],t,end):
                    assert x>=0 and (x+960*phase)%listener.unit==0
                    assert pos in ([],[0]) or all(0<=k<12 for k in pos)
                if s.beat==0:assert not (listener.phase115+round((t-listener.start)/listener.unit))%listener.period
            e.sl=decisions.written(raw,'C',bar,None,3,None)[1]
            data=passage113.shape(e)
            assert start!=ident(0)
            assert all(s.beat==s.t%bar for s in e.sl)
            # Neither unmatched leading fragments nor irregular resets imply a pickup.
            for s in (text+' C3*0.25','| '+text,f'G2*{lead} | C3*{bar/2} | C3*{bar/2} F3*{phase}'):
                assert figures.read(s,'C',bar)['slots'][0].beat==0
            layouts+=1;parts+=len(sl)
    rng=lambda:np.random.default_rng(8)
    notes=[(0,.48,72),(.5,1,74)]
    assert not rhythm.shape(notes,1,80,rng(),'inegal',4,phase=.5)[1]['eligible']
    assert rhythm.shape(notes,1,80,rng(),'inegal',4,phase=3)[1]['eligible']==1
    return dict(layouts=layouts,slots=parts)

def refuse(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid history accepted')

def reject(after):
    from r029.join29 import state_of
    from r024.ledger24 import fingerprint
    corrupt=[dict(phase=0),dict(phase=False),dict(phase=99999),dict(edge=[]),dict(edge=[[-1,123]]),
        dict(edge=[[1,40]]),dict(trim='y'),dict(meter=[7,5]),dict(words=[0]),dict(extra='x')]
    for change in corrupt:
        copy=deepcopy(after)
        copy['body']['pulse110'].update(change)
        copy['digest']=fingerprint(copy['body'])
        try:refuse(lambda:state_of(copy))
        except AssertionError:raise AssertionError(change) from None
    return len(corrupt)

def joined(c,steps):
    import reader,keyaudit,decisions
    from r110 import prefix110 as core
    from r115 import joined115
    from r029 import join29
    import numpy as np
    after=None;stages=[]
    n,d=map(int,c['meter'].split('/'))
    sig=[n,d]
    period,w=core.size(sig)
    bar=period*w
    lower=[];upper=[];tempo=[]
    edge=0
    for j in range(steps):
        q=continued(dict(c,seed=c['seed']+j),after)
        p=reader.chains(**q);proof=verify(p,q)
        join=p['round024']['join29']
        keep=join['keep']
        body=join['after']['body']
        assert keep==len(p['bass'])-2 and not body['closed']
        phase=round(p['structure'][0]['beat']*960)
        assert phase and all(round(s['beat']*960)==(round(s['t']*960)+phase)%bar for s in p['structure'])
        assert body['form106']['past'][-1]==p['round024']['variation106'][0]['played']
        assert len(body['form106']['past'])==min(j+1,8)
        part=body['physical'];start=body['starts'][-1]
        length=part['cut']-start
        assert length==round(p['bass'][keep][1]*960)
        lower.extend((edge+round(t*960),edge+round((t+dur)*960),m)for m,t,dur,_ in p['bass'][:keep])
        upper.extend((edge+r['tick']-start,edge+r['end']-start,r['pitch'])for r in part['rows']
                     if r['tick']>=start and r['track']==2)
        tempo.extend((edge+t-start,u) for t,u in part['tempo']if t>=start)
        runclock=keyaudit.clock(tempo)
        grid=range((-phase)%w,edge+length-phase%w,w)
        words=[core.encode(*core.observe(lower,upper,runclock,w,x)) for x in grid]
        rec=body['pulse110']
        limit=period*core.BAR_LIMIT
        assert rec['phase']==phase and rec['trim']==(len(grid)>limit)
        assert rec['words']==words[-limit:],(rec['words'],words,grid)
        if not j:bad=reject(join['after'])
        # Forecast once the *new* pickup has completed the prior pulse.
        end=bar-phase
        before=edge+end
        span=range((-phase)%w,before,w)[-limit:]
        fake=NS(a=end,env=NS(sl=[NS(beat=phase/960)],score=[dict(on=t,d=d,b=m) for m,t,d,_ in p['bass']]),
            kb=NS(notes=[dict(a=a-edge,u=b-edge,m=m,hand='R') for a,b,m in upper if a>=edge]),
            tempo15=[(t-edge,u)for t,u in tempo if t>=edge])
        with patch.object(core,'_context',NS(get=lambda:joined115.prior(join29.state_of(after)))):
            forecast,history,carried=core.forecast(fake,sig,period,w)
            altered=deepcopy(fake)
            altered.kb.notes.extend([dict(a=end,u=end+w,m=91,hand='R')]*4)
            assert np.array_equal(core.forecast(altered,sig,period,w)[0],forecast)
        assert history==len(span)
        wanted=[core.observe(lower,upper,runclock,w,x) for x in span]
        current=core.pulse.foot(lower,before,w)
        expected=core.predict(sig,period,wanted,current,span.start>=bar,((span.start+phase)//w)%period)
        assert np.array_equal(expected,forecast)
        stages.append(dict(seed=q['seed'],midi=proof['midi'],notes=proof['contacts'],phase=phase/960,
                  kept=keep,words=len(rec['words']),windowTrim=rec['trim'],history=history,carried=carried,
                  previous=len(body['form106']['past'])-1,pause=join['pause_ms']))
        after=json.loads(json.dumps(join['after']))
        # Changes beyond the cut cannot enter the signed observation.
        alt=deepcopy(p)
        for bass in alt['bass'][keep:]:bass[0]=55
        with patch.object(core,'_context',NS(get=lambda:joined115.prior(join29.state_of(q['continuation']['after'])))):
            core.issue(alt)
        assert alt['round024']['join29']['after']==join['after']
        edge+=length
    return dict(stages=stages,rejected=bad)

def test(v):
    spec=run.init(v)
    out=dict(checkpoint=spec['checkpoint'],notation=notation(),cases={})
    print(out,flush=True)
    for label,c in scores():
        if label=='control':continue
        out['cases'][label]=joined(c,6 if label=='quarter' else 3)
        print(label,out['cases'][label]['stages'][-1],flush=True)
    save(D/'meter.json',out)

if __name__=='__main__':test(sys.argv[1])
