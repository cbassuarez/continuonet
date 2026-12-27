"""Fresh, matched target draws on one previously exposed return."""
from pathlib import Path
from unittest.mock import patch
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from probe import init,requests,play,contacts,job,history,target,L

def inputs():
    return [x for k,x in requests().items() if k.startswith('earlier-16-rise-')]

def test(root):
    reader=init(root)
    import keyaudit
    from r024.ledger24 import fingerprint
    from r042 import memory42 as mem
    a,b=inputs()
    assert a[-1]==b[-1]
    x,y=play(a[:-1]),play(b[:-1])
    assert len(x)==len(y)==4
    assert all(job(p)['source']==job(q)['source'] for p,q in zip(x[1:],y[1:]))
    after=[job(c[-1])['after'] for c in (x,y)]
    prior=[mem.measured.checked(t['body']) for t in after]
    assert len(prior[0])==len(prior[1])==16
    assert {z[1]['x'][0] for z in prior}=={-.5,.5}
    def blind(t):
        z=t['body']
        h=z['history30']
        return dict(z,history30=[h[0],dict(h[1],x=h[1]['x'][1:])]+h[2:])
    assert blind(after[0])==blind(after[1])

    select=mem.select
    def screen(read,args,kw,old,keep):
        # Score both prefixes on a common, unchanged first realization.
        tok=mem._active.set((len(old),keep,None))
        try:base=read(*args,**kw)
        finally:mem._active.reset(tok)
        seen=mem.observations(base,keyaudit.decode(reader.verified42(base)))
        opts=[list(mem.opportunities(base,z,seen)) for z in prior]
        assert len(opts[0])==len(opts[1])<=1
        if opts[0]:
            left,right=opts[0][0],opts[1][0]
            assert left['lag']==right['lag']==16 and left['event']==right['event']==1
            assert left['baseline']==right['baseline']
            row.update(delta=[left['delta'],right['delta']],baseline=left['baseline'],
                       choices=[left['choice'],right['choice']])
        return base

    def call(i):
        p=reader.chains(**dict(a[-1],seed=seed,continuation=dict(keep=None,after=after[i])))
        reader.verified42(p)
        return p

    def summary(p):
        return (job(p)['source'],fingerprint(p['fingering']),target(p))
    def preceding(p):
        body=job(p)['after']['body']
        w=body['physical']
        cut=round(p['bass'][1][1]*960)
        return (w['tempo'],job(p)['pause_ms'],p['registration'],p['structure'],
                [r for r in w['rows'] if r['tick']<cut])
    with (L/'sixteen.jsonl').open('w') as out:
        for seed in range(426000,426512):
            row=dict(seed=seed)
            try:
                with patch.object(mem,'select',screen):base=call(0)
            except reader.NoReading:row['failure']=True
            else:
                if len(set(row.get('choices',[])))==2:
                    both=[call(i) for i in range(2)]
                    assert preceding(both[0])==preceding(base)==preceding(both[1])
                    row.update(base=summary(base),played=[summary(p) for p in both],
                               reports=[p['round024']['memory42'] for p in both],controls={})
                    for i,r in enumerate(row['reports']):
                        assert r['reference']==job(base)['source']
                        assert r['offers'][0]['choice']==row['choices'][i]
                    for mode in ['recent','timing','cue-muted','prior-muted']:
                        def ctrl(xs,lag):return mem.net.score(xs,lag,mode)
                        with patch.object(mem,'correction',ctrl):
                            pair=[summary(call(i)) for i in range(2)]
                        assert pair[0]==pair[1]
                        row['controls'][mode]=pair[0]
                    row.update(changed=target(both[0])!=target(both[1]))
                    print(seed,row['choices'],row['changed'],flush=True)
            print(json.dumps(row),file=out,flush=True)
if __name__=='__main__':test(sys.argv[1])
