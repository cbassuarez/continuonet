"""Small melodic cells from ACoRD upper-key attacks, including inner fingers.

Run from this folder with python3 -B figura10.py to rebuild and test.
No named ornaments or finger assignments are present in the source.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import median
from typing import NamedTuple
import json,math

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/figura10.json'
REPORT=ROOT/'results/figura10.json'
TRAIN=(1,2,3)
TEST=(4,5)
class Attack(NamedTuple):
    m:int
    t:float
    u:float
    i:int
    bass_distance:float
    raw:int

def voices():
    import trajectories as tr
    scores,takes,midi=tr.inputs()
    for r in takes:
        key=r['piece'],r['player'],r['take']
        score=scores[r['piece']]
        g=r['groups']
        raw=midi[key]
        anchors={(s['b'],a['t']) for s,a in zip(score,g) if a['t'] is not None}
        index={(m,t):(i,d) for i,(m,t,d) in enumerate(raw)}
        seen=set()
        upper=[]
        # Alignments only identify the local bass. Read original releases
        # from the recording. The same key can appear in overlapping groups.
        for i,(s,a,b) in enumerate(zip(score,g,g[1:])):
            if (s['b'],a['t']) not in index or (score[i+1]['b'],b['t']) not in index:continue
            if abs(s['on']+s['d']-score[i+1]['on'])>1.e-6:continue
            if not .115<b['t']-a['t']<5:continue
            for m,t,_ in a['notes']:
                if m<max(48,s['b']+4) or (m,t) in anchors or (m,t) in seen:continue
                if not a['t']-.08<=t<b['t']:continue
                j,d=index[m,t]
                if d<.024:continue
                seen.add((m,t))
                dist=min(abs(t-a['t']),abs(t-b['t']))
                upper.append(Attack(m,t,t+d,i,dist,j))
        yield key,sorted(upper,key=lambda q:q.raw)

def strands(upper):
    # Match each release to at most one attack and vice versa. Penalize
    # leaps, large gaps and overlapping chord fingers. Higher held keys
    # do not exclude a gesture in an inner part.
    edges=[]
    for i,a in enumerate(upper):
        for j in range(i+1,len(upper)):
            b=upper[j]
            dt=b.t-a.t
            if dt>.395:break
            if dt<.050 or b.i-a.i not in (0,1) or not 1<=abs(b.m-a.m)<=4:continue
            gap=b.t-a.u
            if not -min(.050,.47*dt)<=gap<=min(.132,.66*dt):continue
            if any(a.t+.033<c.t<b.t-.033 and abs(c.m-a.m)<=2 for c in upper[i+1:j]):continue
            score=abs(gap+.006)+.14*dt+.009*abs(a.m-b.m)+.035*(abs(a.m-b.m)>2)
            edges.append((score,i,j))
    forward={};occupied=set()
    for cost,i,j in sorted(edges):
        if i not in forward and j not in occupied:
            forward[i]=j
            occupied.add(j)
    for i in range(len(upper)):
        if i in occupied or i not in forward:continue
        seq=[upper[i]]
        while i in forward:
            i=forward[i]
            seq.append(upper[i])
        if len(seq)>=3:yield seq

def offsets(seq):
    # A semitone or whole tone suggests one written step, three or four
    # semitones suggest two. Reject inconsistent chromatic inflections.
    steps=[0];leaps=0
    for a,b in zip(seq,seq[1:]):
        d=b.m-a.m
        leaps+=int(abs(d)>2)
        steps.append(steps[-1]+(1 if d>0 else -1)*(1+int(abs(d)>2)))
    if 3*leaps>len(seq) or max(steps)-min(steps)>4:return
    actual=sorted(set(zip(steps,(a.m for a in seq))))
    if any(not 1<=p-o<=2 or b-a!=1 for (a,o),(b,p) in zip(actual,actual[1:])):return
    return tuple(steps)

def shape(seq):
    if seq[-1].t-seq[0].t>.235*(len(seq)-1):return
    if not any(a.bass_distance>.068 for a in seq[1:-1]):return
    if any(b.m==a.m and b.t-a.t<.137 for i,a in enumerate(seq) for b in seq[i+2:]):return
    return offsets(seq)

def examples():
    # A longer chain can offer several playable windows. Keep raw chain IDs
    # and count distinct chains when reporting support.
    for key,notes in voices():
        for chain in strands(notes):
            for i in range(len(chain)-2):
                for n in range(3,min(8,len(chain)-i)+1):
                    seq=chain[i:i+n]
                    steps=shape(seq)
                    if steps is None:continue
                    gaps=[b.t-a.t for a,b in zip(seq,seq[1:])]
                    # The final hold is censored when a grip changes.
                    # Bound it by local pulse before normalising.
                    hold=min(2.2*median(gaps),max(.65*median(gaps),seq[-1].u-seq[-1].t))
                    span=sum(gaps)+hold
                    on=tuple(round((a.t-seq[0].t)/span,6) for a in seq)
                    yield dict(work=key[0],player=key[1],take=key[2],pos=seq[0].i,
                        chain=(*key,chain[0].raw),raw=[a.raw for a in seq],steps=steps,
                        on=on,span=round(span,6),full=n==len(chain))

def family(s):
    if len(set(s))==2:return 'neighbor' if len(s)==3 else 'alternation'
    if all(a<b for a,b in zip(s,s[1:])) or all(a>b for a,b in zip(s,s[1:])):return 'line'
    if min(s)<0<max(s) and s[-1]==0:return 'turn'
    if len(s)>=5 and sum(a==b for a,b in zip(s,s[2:]))>=2:return 'mixed'
    return 'arch' if s[-1]==0 else 'escape'

def intervals(s):
    return tuple(b-a for a,b in zip(s,s[1:]))

def relation(a,b):
    if not a:return 'new'
    if a==b:return 'repeat'
    if b[:len(a)]==a:return 'extend'
    if a[:len(b)]==b:return 'shorten'
    if a[:3]==b[:3]:return 'new_tail'
    if a[:3]==tuple(-x for x in b[:3]):return 'invert'
    if a[1]==b[1] or intervals(a)[-2:]==intervals(b)[-2:]:return 'answer'
    return 'new'

def pairs(rows):
    # Take number orders successive recorded attempts at a particular
    # score position. Here "position" means the same written bass event.
    chosen={}
    for x in rows:
        k=x['work'],x['pos'],x['player'],x['take']
        if k not in chosen or len(x['steps'])>len(chosen[k]):chosen[k]=x['steps']
    series=defaultdict(list)
    for k in sorted(chosen):series[k[:-1]].append(chosen[k])
    return [(a,b) for v in series.values() for a,b in zip(v,v[1:])]

FEATURES=['same','first_motion','first_two_motions','first_three_motions','last_motion',
          'last_two_motions','reflected_opening','same_length','near_length','same_end','same_family']

def features(a,b):
    u,v=intervals(a),intervals(b)
    return [a==b,u[0]==v[0],u[:2]==v[:2],len(u)>=3 and u[:3]==v[:3],
            u[-1]==v[-1],u[-2:]==v[-2:],u[:2]==tuple(-x for x in v[:2]),
            len(a)==len(b),abs(len(a)-len(b))<=1,a[-1]==b[-1],family(a)==family(b)]

def mass(rows):
    # Give each extracted chain one vote, discounting components relative
    # to the full line. Square-root discount the most prolific players.
    weight=lambda x:len(x['steps'])**2*(2 if x['full'] else 1)
    chains=Counter()
    by_player=defaultdict(set)
    for x in rows:
        chains[x['chain']]+=weight(x)
        by_player[x['player']].add(x['chain'])
    return [weight(x)/(chains[x['chain']]*math.sqrt(len(by_player[x['player']]))) for x in rows]

def rhythms(rows,weights):
    # Use complete donor IOI vectors. Medoids give observed onset patterns
    # with an explicit source and coherent acceleration and deceleration.
    import numpy as np
    x=np.array([r['on'] for r in rows])
    w=np.array(weights)
    dist=np.abs(x[:,None,:]-x[None,:,:]).sum(axis=-1)
    medoids=[int(np.argmin(dist@w))]
    cap=min(4,1+int(math.log2(len(set(r['chain'] for r in rows)))/2))
    for _ in range(cap-1):
        nearest=dist[:,medoids].min(axis=1)
        loss=np.minimum(nearest[None,:],dist)@w
        j=int(loss.argmin())
        if j in medoids or loss[j]>=.90*(nearest@w):break
        medoids.append(j)
    labels=np.argmin(dist[:,medoids],axis=1)
    result=[]
    for i,j in enumerate(medoids):
        donor=rows[j]
        result.append(dict(on=donor['on'],seconds=donor['span'],
                   probability=float(w[labels==i].sum()/w.sum()),
                   source=[*donor['chain'][:3],donor['pos'],donor['raw']]))
    return result

def fit(rows):
    import numpy as np
    by_shape=defaultdict(list)
    for x,w in zip(rows,mass(rows)):by_shape[x['steps']].append((x,w))
    cand=sorted(by_shape)
    base=np.array([sum(w for x,w in by_shape[s]) for s in cand])
    base=base/base.sum()
    pp=pairs(rows)
    x=np.array([[features(a,s) for s in cand] for a,b in pp],float)
    y=np.array([cand.index(b) for a,b in pp])
    beta=np.zeros(len(FEATURES))
    for _ in range(24):
        logits=np.log(base)+x@beta
        prob=np.exp(logits-logits.max(axis=1,keepdims=True))
        prob/=prob.sum(axis=1,keepdims=True)
        dx=x-(prob[...,None]*x).sum(axis=1,keepdims=True)
        g=dx[np.arange(len(y)),y].sum(axis=0)-4*beta
        v=dx.reshape(-1,len(beta))
        h=(v.T*prob.ravel())@v+4*np.eye(len(beta))
        step=np.linalg.solve(h,g)
        beta+=step
        if np.abs(step).max()<1.e-8:break
    shapes=[]
    for s,p in zip(cand,base):
        occ,w=zip(*by_shape[s])
        shapes.append(dict(steps=s,base=float(p),family=family(s),support=len(set(x['chain'] for x in occ)),
                           players=len(set(x['player'] for x in occ)),timings=rhythms(occ,w)))
    return dict(source='ACoRD MIDI, see SOURCES.md',works=sorted(set(x['work'] for x in rows)),
                pairs=len(pp),features=FEATURES,beta=beta.tolist(),shapes=shapes)

@lru_cache(maxsize=1)
def model():
    d=json.loads(MODEL.read_text())
    assert d['works']==list(TRAIN) and d['features']==FEATURES
    for x in d['shapes']:x['steps']=tuple(x['steps'])
    return d

def score(model,a,b,p):
    if not a:return p
    return p*math.exp(sum(w for w,hit in zip(model['beta'],features(a,b)) if hit))

@lru_cache(maxsize=2048)
def _rank(prev):
    d=model()
    out=[(score(d,prev,r['steps'],r['base']),r,relation(prev,r['steps'])) for r in d['shapes']]
    return sorted(out,key=lambda item:-item[0])

@lru_cache(maxsize=1)
def _rhythms():
    return {r['steps']:r['timings'] for r in model()['shapes']}

def timings(steps):
    """Measured alternatives for a signed contour. Treat rows as read-only.
    Each row has keys on, seconds, probability and source. Unknown gives [].
    """
    s=tuple(int(v) for v in steps)
    return _rhythms().get(s,[])

def options(previous=None, *, end=None, nmin=3, nmax=8, limit=24, variant=False, rng=None):
    """Return weighted candidates using signed diatonic offsets from attack 1.

    on is normalized by total span including terminal hold, starting at 0.
    With a NumPy random generator draw each contour's rhythm from its medoids,
    otherwise use the central medoid. Filter optional end before limiting.
    Passing variant=True conditions on change. No synthetic fallback.
    """
    prev=tuple(int(v) for v in previous) if previous is not None else ()
    if len(prev)<2:prev=()
    if prev and prev[0]!=0:prev=tuple(v-prev[0] for v in prev)
    result=[]
    if limit is not None and limit<=0:return []
    for w,r,link in _rank(prev):
        s=r['steps']
        if (end is not None and s[-1]!=end) or not nmin<=len(s)<=nmax:continue
        if variant and link=='repeat':continue
        reps=r['timings']
        timing=reps[0]
        if rng is not None and len(reps)>1:
            u=float(rng.random())
            for timing in reps:
                u-=timing['probability']
                if u<=0:break
        result.append(dict(steps=list(s),on=list(timing['on']),weight=w,support=r['support'],
                           family=r['family'],relation=link,seconds=timing['seconds']))
        if limit and len(result)>=limit:break
    total=sum(r['weight'] for r in result)
    for r in result:r['weight']/=total
    return result

def describe(rows):
    return dict(chains=len(set(x['chain'] for x in rows)),windows=len(rows),
        full_chains=sum(x['full'] for x in rows),
        players=len(set(x['player'] for x in rows)),
        scores=sorted(set(x['work'] for x in rows)),
        length_windows=dict(Counter(len(x['steps']) for x in rows)),
        contours=len(set(x['steps'] for x in rows)),
        distinct_turns=len(set(x['steps'] for x in rows if family(x['steps'])=='turn')),
        distinct_by_family=dict(Counter(family(s) for s in sorted(set(x['steps'] for x in rows)))),
        same_location_pairs=len(pairs(rows)))

def evaluate_pairs(data,pp,changed):
    # Conditional score over the training vocabulary. Always show coverage:
    # an unseen contour has no candidate and no finite closed-set log loss.
    base={r['steps']:r['base'] for r in data['shapes']}
    eligible=[(a,b) for a,b in pp if not changed or a!=b]
    losses=[]
    hits=[]
    for a,b in eligible:
        if b not in base:continue
        choices={s:w for s,w in base.items() if not changed or a!=s}
        post={s:score(data,a,s,p) for s,p in choices.items()}
        losses.append([-math.log(u[b]/sum(u.values())) for u in (choices,post)])
        hits.append([int(max(u,key=u.get)==b) for u in (choices,post)])
    def mean(x):return [sum(q)/len(q) for q in zip(*x)] if x else None
    return dict(pairs=len(eligible),in_vocabulary=len(losses),unseen=len(eligible)-len(losses),
                nats=mean(losses),top1=mean(hits))

def placement(data,rows):
    """Mean univariate CRPS across noninitial attacks in normalized time."""
    import numpy as np
    bank={r['steps']:r for r in data['shapes']}
    def sampler(choices):
        y=np.asarray([x['on'][1:] for r in choices for x in r['timings']])
        w=np.asarray([x['probability']*r['base'] for r in choices for x in r['timings']])
        w/=w.sum()
        spread=float(w@np.abs(y[:,None,:]-y[None,:,:]).mean(axis=-1)@w)/2
        return lambda x:float(w@np.abs(x-y).mean(axis=1))-spread
    shape_lookup={s:sampler([v]) for s,v in bank.items()}
    length_lookup={n:sampler([r for s,r in bank.items() if len(s)==n])
                   for n in set(map(len,bank))}
    errors=[]
    for row in rows:
        s=row['steps'];n=len(s)
        if s not in bank:continue
        t=np.asarray(row['on'][1:])
        errors.append([float(np.abs(t-np.arange(1,n)/n).mean()),
                       length_lookup[n](t),shape_lookup[s](t)])
    return dict(windows=len(rows),in_vocabulary=len(errors),
                mean_crps=np.mean(errors,axis=0).tolist() if errors else None)

def evaluation(data,rows):
    pp=pairs(rows)
    return dict(summary=describe(rows),all=evaluate_pairs(data,pp,False),
                changed=evaluate_pairs(data,pp,True),timing=placement(data,rows))

def test():
    import numpy as np
    data=model()
    assert len(data['shapes'])==len({r['steps'] for r in data['shapes']})
    assert abs(sum(r['base'] for r in data['shapes'])-1)<1.e-9
    assert all(math.isfinite(x) for x in data['beta'])
    for key in ('repeat','extend','shorten','new_tail','invert','answer','new'):
        assert any(link==key for s in ((0,-1,0),(0,-1,0,1,0),(0,-1,0,1,2,0))
                   for _,_,link in _rank(s))
    for r in data['shapes']:
        s=r['steps']
        assert 3<=len(s)<=8 and s[0]==0 and all(1<=abs(k)<=2 for k in intervals(s))
        assert r['support']>=r['players']>=1 and r['base']>0
        assert timings(list(s))==r['timings']
        assert abs(sum(t['probability'] for t in r['timings'])-1)<1.e-9
        for t in r['timings']:
            on=t['on']
            assert t['source'][0] in TRAIN and len(t['source'][-1])==len(on)==len(s)
            assert on[0]==0 and all(a<b for a,b in zip(on,on[1:])) and on[-1]<1
            assert t['seconds']>0 and t['probability']>0
    rng=np.random.default_rng(3100)
    for end in range(-4,5):
        for prev in [None,[0,-1,0],np.array([0,1,0,-1,0]),[1,2]]:
            ps=options(prev,end=end,nmin=3,nmax=7,variant=True,rng=rng)
            if ps:assert abs(sum(r['weight'] for r in ps)-1.)<1.e-9
            assert all(r['steps'][-1]==end and r['relation']!='repeat' for r in ps)
    assert not options(end=5) and not options(nmin=9)
    first=options([0,-1,0],limit=None)
    shifted=options([4,3,4],limit=None)
    assert first==shifted
    assert options([0,1,0],limit=None)!=first
    assert options(limit=None)!=first
    assert len(list(strands([Attack(64,.0,.45,0,.0,0),
                             Attack(65,.12,.49,0,.12,1),
                             Attack(67,.24,.63,0,.24,2)])))==0
    assert offsets([Attack(k,0,.1,0,.1,i) for i,k in enumerate([64,65,66,65,64])])==(0,1,2,1,0)
    assert offsets([Attack(k,0,.1,0,.1,i) for i,k in enumerate([64,66,65])]) is None
    print('Validated contour bank, source split, onset order, variants and chord-spread control.')

def train():
    rows=list(examples())
    fitted=[x for x in rows if x['work'] in TRAIN]
    data=fit(fitted)
    assert data['works']==list(TRAIN)
    # Preserve links to raw key attacks for every timing, including rare cells.
    donors={(x['work'],x['player'],x['take'],x['pos'],tuple(x['raw'])):x for x in fitted}
    for r in data['shapes']:
        for t in r['timings']:
            ref=t['source']
            x=donors[(*ref[:4],tuple(ref[4]))]
            assert x['steps']==r['steps'] and x['on']==t['on'] and x['span']==t['seconds']
    MODEL.write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')
    model.cache_clear()
    _rank.cache_clear()
    _rhythms.cache_clear()
    test()
    result=dict(
        source='ACoRD performances in acord.zip. Match aligned.json anchors to original MIDI, read note releases from the original. See SOURCES.md.',
        timing_source_indices='Each medoid records work, player, take, zero-based score event, then zero-based raw MIDI note indices in align.load_midi order.',
        extraction='Greedy release-to-attack continuity with local timing and register bounds. At least one interior attack clear of the written bass. Steps inferred from semitone spans. Overlapping windows from the same chain share one vote before square-root player adjustment.',
        pairing='For each work, bass position, player and take, keep the longest available contour. Tie breaks choose the earliest. Pair successive available takes at that position. Different bass positions in one take are not paired. The recorded order is a proxy for related readings, without variation labels.',
        model='Ridge-regularized conditional softmax over observed contours with log chain-weighted frequency offset. The changed analysis removes the preceding contour from both choices. No held-out contour is added to the training vocabulary.',
        pair_columns=['frequency_prior','conditioned_on_previous'],
        timing_columns=['even_subdivision','empirical_length','empirical_contour'],
        timing_metric='Mean CRPS per noninitial onset in units of the normalized window. Conditions on known attack count or known full contour. The terminal hold is clipped to 0.65–2.2 times the median inter-attack time. Overlapping windows are dependent.',
        limits='These are inferred short upper strands. A step may be structural or pass between voices. Repeated recorded takes do not establish intentional development. Shared players and small, unequal test sets limit generalization. Report log loss only where the target is in the training vocabulary.',
        training=describe(fitted),timing_medoids=sum(len(r['timings']) for r in data['shapes']),
        features=dict(zip(FEATURES,data['beta'])),leave_training_work_out={},held_out={})
    for piece in TRAIN+TEST:
        train_model=fit([r for r in fitted if r['work']!=piece]) if piece in TRAIN else data
        assert piece not in train_model['works']
        fold='leave_training_work_out' if piece in TRAIN else 'held_out'
        result[fold][piece]=evaluation(train_model,[r for r in rows if r['work']==piece])
    REPORT.write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print('Training',result['training'],'medoids',result['timing_medoids'])
    for k,v in result['held_out'].items():
        print('Work',k,v['all'],v['changed'],v['timing'])
    return result

if __name__=='__main__':
    import sys
    test() if '--test' in sys.argv else train()
