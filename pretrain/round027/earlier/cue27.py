"""Re-observe a verified post-solve change. The subsequent draw is only a numeric test."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,os,sys
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round027/earlier'
PLAYER=ROOT/'local/round027/player-649a11f52f6e'
PIN='f68801bb8d232f8f3782417deda3c9dd82f798d339ea88d51a1268694a7aaf5b'
CASES={
    'long':('C3*2 E3*2 | A2*2 D3*2 | F2*2 A2*2 | D3*2 G2*2',78),
    'steps':('C3 D3 E3 F3 | E3 D3 C3 D3',68),
}


def start():
    raw=(PLAYER/'r027/manifest.json').read_bytes()
    assert sha256(raw).hexdigest()==PIN
    for name,digest in json.loads(raw)['files'].items():
        assert sha256((PLAYER/name).read_bytes()).hexdigest()==digest
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))


def read(p):
    import reader,keyaudit
    from r027 import memory27
    raw=reader.verified27(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    assert ppq==960
    clock=keyaudit.clock(tempo)
    bass=[(round(t*ppq),m,clock(round(t*ppq))) for m,t,*_ in p['bass']]
    assert sorted((a,m) for a,b,m,h in notes if h==0)==[(a,m) for a,m,_ in bass]
    upper=[(a,m,clock(a)) for a,b,m,h in notes if h==2]
    n=len(bass)-1
    xs=memory27.observe([s for s in p['structure'] if s['event']<n],'2/2',bass,upper,n)
    return sha256(raw).hexdigest(),notes,tempo,bass,xs


def sample(seed,v,offset):
    """Original playback.possible tolerance. Retain all outcomes consistent with rounding."""
    z=np.array(v['entry_probs'])
    noise=np.random.default_rng([seed,v['slot'],14001]).gumbel(size=3)
    change=np.array([0,-offset/2,offset/2])
    lo=np.log(np.maximum(1.e-300,z-.000006))+noise+change
    hi=np.log(z+.000006)+noise+change
    return [k for k in range(3) if hi[k]>=max(lo)]


def witness(p,a,b):
    return [r for r in p['fingering']['assignments'] if
            r['track']!=2 or r['tick']<a or r['tick']>=b]


def experiment(case,seed,counts,declines):
    import reader
    from r024.strokes import strokes24
    from r027 import memory27 as net
    text,bpm=CASES[case]
    cfg=dict(text=text,bpm=bpm,key='C',meter='2/2',seed=seed,instrument='harpsichord',
             school='continuo',passes=3,finish='C3*4')
    p=reader.chains(**cfg)
    traced=reader.chains(**cfg,repeat={'trace':True})
    counts['takes']+=1
    src,notes,tempo,bass,x=read(p)
    assert reader.verified27(p)==reader.verified27(traced)
    assert p['fingering']['assignments']==traced['fingering']['assignments']
    targets=defaultdict(list)
    for v in traced['voicelines']:
        for echo in v.get('echo25',[]):
            j,d=echo['event'],echo['lag']
            assert d in (8,16) and echo['observed']['flag']==x[j-d][0]+.5
            assert echo['prediction']['recent_flags']==[int(a[0]+.5) for a in x[j-4:j]]
            targets[j-d].append((v,j,d))
            counts['targets']+=1
    counts['earlier_sites']+=len(targets)
    for k,eligible in targets.items():
        i,=[i for i,s in enumerate(p['structure']) if s['event']==k]
        a,b=[z[0] for z in bass[k:k+2]]
        for mode in strokes24.MODES:
            if mode in ('off','redistribute'):
                continue
            counts['screened']+=1
            try:
                strokes24._group(p,i,mode)
            except strokes24.Decline as exc:
                declines[str(exc)]+=1
                continue
            counts['requested']+=1
            q=strokes24.apply(p,mode,event=k)
            if not q['strokes24']['applied']:
                declines[q['strokes24']['declines'][0]['reason']]+=1
                continue
            counts['accepted']+=1
            digest,new,clock,base,y=read(q)
            assert digest!=src and clock==tempo and base==bass
            assert q['strokes24']['reference']==src and q['strokes24']['change']['event']==k
            assert p['registration']==q['registration']
            def outside(data):
                return sorted(r for r in data if r[3]!=2 or not a<=r[0]<b)
            assert outside(new)==outside(notes)
            assert all(r[1]<=b for r in new+notes if r[3]==2 and a<=r[0]<b)
            def fingers(piece):
                return [r for r in piece['fingering']['assignments'] if r['track']!=2]
            if fingers(q)!=fingers(p):
                counts['other_hand_refingered']+=1
                continue
            strict=witness(p,a,b)==witness(q,a,b)
            assert x[:k]==y[:k] and x[k+1:]==y[k+1:] and x[k][1:]==y[k][1:]
            if x[k][0]==y[k][0]:
                counts['same_flag']+=1
                continue
            counts['one_flag']+=1
            counts['strict_one_flag']+=int(strict)
            for v,j,lag in eligible:
                left={m:net.score(x[:j],lag,m) for m in net.MODES}
                right={m:net.score(y[:j],lag,m) for m in net.MODES}
                assert all(left[m]==right[m] for m in net.MODES if m!='full')
                delta=right['full']-left['full']
                original=sample(seed,v,0)
                chosen,=[g['chosen'] for g in v['priority05'] if g['head']==1]
                assert chosen in original
                l,r=[sample(seed,v,u['full']) for u in (left,right)]
                possible=any(m!=n for m in l for n in r) and delta!=0
                counts['pairs']+=1
                counts['changed']+=int(delta!=0)
                counts['possible']+=int(possible)
                yield dict(case=case,seed=seed,mode=mode,cue=k,target=j,lag=lag,strict=strict,
                    source=src,stroke=digest,flags=[int(x[k][0]+.5),int(y[k][0]+.5)],
                    correction=[left['full'],right['full']],delta=delta,controls={m:left[m] for m in left if m!='full'},
                    uncorrected=original,draws=[l,r],possible=possible)


def main():
    start()
    counts,declines=Counter(),Counter()
    rows=[]
    for case in ('steps','long'):
        for seed in range(25121,25153):
            rows.extend(experiment(case,seed,counts,declines))
            if seed%8==0:
                print(case,seed,counts,flush=True)
    by={}
    for lag in (8,16):
        trials=[r for r in rows if r['lag']==lag]
        by[lag]=dict(pairs=len(trials),strict=sum(r['strict'] for r in trials),
                     targets=len({(r['case'],r['seed'],r['target']) for r in trials}),
                     changed=sum(r['delta']!=0 for r in trials),possible=sum(r['possible'] for r in trials),
                     minimum=min((r['delta'] for r in trials),default=None),
                     maximum=max((r['delta'] for r in trials),default=None),
                     modes=Counter(r['mode'] for r in trials))
    report=dict(player=PLAYER.name,pin=PIN,counts=counts,declines=declines,by_lag=by,
                examples=[next(r for r in rows if r['lag']==k and r['strict']) for k in by if by[k]['strict']])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'pairs.json').write_text(json.dumps(rows,indent=1,allow_nan=False)+'\n')
    (HERE/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(by)


if __name__=='__main__':
    main()
