"""Prospective input from a verified reference. A changed prefix invalidates the intervention."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import sys,os,json,math
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from track26 import Track
from run import OUT,old
import echo_panel


def weights():
    with np.load(OUT/'full.npz') as src:
        full={k:v.tolist() for k,v in src.items()}
    return full


def history(p):
    import reader,keyaudit
    from r025.returns import returns25
    notes,tempo,ppq=keyaudit.decode(reader.verified26(p))
    time=keyaudit.clock(tempo)
    start=[round(n[1]*ppq) for n in p['bass']]+[round(p['length']*ppq)]
    rows=[]
    slots=[s for s in p['structure'] if not s['part']]
    for k,(bass,t,q,_) in enumerate(p['bass']):
        s=slots[k]
        a,b=start[k:k+2]
        d=(time(b)-time(a))/(1000*ppq)
        fresh=[(m,(time(u)-time(a))/(1000*ppq)) for u,v,m,h in notes if h==2 and a<=u<b]
        assert q==s['d'] and s['event']==k
        flag=returns25.activity(bass,d,fresh)
        sc=returns25.written(q,s['beat'],'2/2')
        rows.append([flag-.5,*sc[1:],math.log2(d/(q*1000))])
    return rows


def correction(x,full,mode):
    p=Track()
    if mode!='packed':
        p.weights=full
    for row in (x[-4:] if mode=='recent' else x):
        p.advance(row,neutral=mode=='clock')
    return p.prior()


def possible(seed,v,delta):
    z=np.array(v['entry_probs'])
    noise=np.random.default_rng([seed,v['slot'],14001]).gumbel(size=3)
    chosen,=[g['chosen'] for g in v['priority05'] if g['head']==1]
    lo=np.log(np.maximum(1e-300,z-.000006))+noise
    hi=np.log(z+.000006)+noise
    assert hi[chosen]>=max(lo)
    shift=np.array([0,-delta/2,delta/2])
    return any(hi[k]+shift[k]>=lo[chosen]+shift[chosen] for k in range(3) if k!=chosen)


def play(cfg,source,j,delta,x):
    import reader
    from r025.returns import echo25
    native=echo25.adjust
    def tilt(p,i,h,z):
        z=native(p,i,h,z)
        if h==1 and p.env.sl[i].event==j and p.log[-1].get('echo25'):
            return [z[0],z[1]-delta/2,z[2]+delta/2]
        return z
    try:
        with reader._LOCK,echo25.matched(source),patch.object(echo25,'adjust',tilt):
            changed=reader.chains(**cfg,repeat={'trace':True})
    except reader.NoReading:
        return dict(status='refused')
    if reader.verified26(changed)==reader.verified26(source):
        return dict(status='same')
    comp=echo_panel.compare(source,changed,j)
    exact=all(comp[k] for k in ('prefix','complete_prior','clock','tempo','fingers','left','left_fingers',
              'registration','bass','seed','omit','before'))
    y=history(changed)
    exact=exact and x[:j]==y[:j] and bool(changed['voicelines'][j].get('echo25'))
    status='verified' if exact and comp['distinct'] else 'withheld'
    if status=='verified' and y[j][0]!=x[j][0]:
        status='activity'
    return dict(status=status,midi=changed['round024']['sha256'],detail=comp)


def main(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    full=weights()
    logs=[]
    totals=Counter()
    counts={k:Counter() for k in ('full','recent','clock','packed')}
    for case in ('steps','long'):
        stable=False
        for seed in range(25121,25153):
            cfg=echo_panel.config(case,seed)
            totals['scores']+=1
            p=reader.chains(**cfg,repeat={'trace':True})
            x=history(p)
            seen=set()
            for row in p['voicelines']:
                for echo in row.get('echo25',[]):
                    j=echo['event']
                    totals['eligible']+=1
                    assert echo['observed']['flag']==x[j-echo['lag']][0]+.5
                    assert echo['prediction']['recent_flags']==[int(a[0]+.5) for a in x[j-4:j]]
                    if j in seen:
                        continue
                    seen.add(j)
                    totals['unique']+=1
                    offsets={k:correction(x[:j],full,k) for k in counts}
                    cross={k:bool(possible(seed,row,d)) for k,d in offsets.items()}
                    log=dict(seed=seed,case=case,event=j,offsets=offsets,cross=cross,source=p['round024']['sha256'])
                    logs.append(log)
                    if not any(cross.values()) and stable:
                        continue
                    if not any(cross.values()):
                        stable=True
                    trials=log['trials']={}
                    for k,d in offsets.items():
                        result=trials[k]=play(cfg,p,j,d,x)
                        counts[k][result['status']]+=1
                        if not cross[k]:
                            assert result['status']=='same'
                    for k in ('recent','clock','packed'):
                        if trials[k].get('midi')!=trials['full'].get('midi'):
                            totals[k+'_different']+=1
            if seed%8==0:
                print(case,seed,totals,flush=True)
    assert totals['eligible']==239
    old.save(OUT/'playback.json',logs)
    old.save(HERE/'playback.json',dict(player=player.name,counts=counts,totals=totals,
        comparisons=[r for r in logs if 'trials' in r]))
    print(totals,counts)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
