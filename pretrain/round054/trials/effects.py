"""Post-capture check of the audible consequences of a newly solved passage."""
from collections import Counter
from pathlib import Path
import gzip,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run54 import OUT,HERE,PRE,keys
sys.path.insert(0,str(PRE/'round043/transfer'))
from audit import length
import numpy as np

def delta(a,b):
    p,q=a['physical'],b['physical']
    left=keys(p['rows'])
    right=keys(q['rows'])
    mask=set(b['flow']['slots'])
    if b['ending']:mask.add(len(b['slots'])-1)
    def selected(rows,track,metric):
        return sorted(metric(t,u,m) for t,u,m,h in rows if h==track)
    def diff(track,metric):return selected(left,track,metric)!=selected(right,track,metric)
    def remaining(rows):
        return [(j,m,t,u) for j,v in enumerate(a['slots']) if j not in mask
                for t,u,m,h in rows if h==2 and v['a']<=t<v['b']]
    def same_keys(x):
        return [(j,m) for j,m,t,u in remaining(x)]
    def prior(target,j):
        s=a['slots'][j]
        return any(t==s['a'] and h==2 and target==m for t,u,m,h in right)
    old=[(j,x['prior'][-1]) for j,x in enumerate(a['lines'][:len(a['slots'])]) if x.get('prior')]
    lost=[(j,k) for j,k in old if not prior(k,j)]
    keep=[(j,x['prior'][-1]) for j,x in enumerate(b['lines'][:len(a['slots'])]) if x.get('prior')]
    missing=[(j,k) for j,k in keep if not prior(k,j)]
    external=[(j,k) for j,k in lost if not {j,j-1}&mask]
    moves=[length(q['tempo'],0,s['a'])-length(p['tempo'],0,s['a']) for s in a['slots']]
    rel={t:(u,m) for t,u,m,h in left if h==0}
    end=[abs(length(p['tempo'],u,rel[t][0])) for t,u,m,h in right if h==0 and t in rel]
    hold=[(v['tick'],v['end'],v['pitch']) for v in p['rows'] if v['track']==2 and
          any(v['tick']<b['slots'][i]['a']<v['end'] for i in b['flow']['slots'][1:])]
    remaining_holds=sum((t,u,m,2) in right for t,u,m in hold)
    duration=length(q['tempo'],0,q['cut'])-length(p['tempo'],0,p['cut'])
    return dict(index=b['index'],route=b['route'],arm=b['arm'],
        bass_ticks=diff(0,lambda t,u,m:(t,m)),bass_release=diff(0,lambda t,u,m:(u,m)),
        bass_largest_lift_ms=round(max(end,default=0),2), other_left=diff(1,lambda t,u,m:(t,u,m)),
        left_pitches=diff(1,lambda t,u,m:m), changed_posture=[j for j,(x,y) in
          enumerate(zip(a['structure'],b['structure'])) if x['voicing']!=y['voicing']],
        duration_ms=round(duration,2),offset_ms=round(max(map(abs,moves)),2),
        beyond_order=same_keys(left)!=same_keys(right),
        beyond_multiset=Counter(same_keys(left))!=Counter(same_keys(right)),
        old_binds=len(old),old_destinations_no_longer_struck=len(lost),outside_binds=len(external),
        new_binds=len(keep),new_missing=len(missing),crossing=len(hold),same_crossing=remaining_holds)

def wave(r,seed,weights):
    selected=Counter()
    previous=''
    prior_pitch=None
    for j in r['flow']['slots']:
        log=r['lines'][j]['flow54']
        x=log['proposal']
        grip=r['structure'][j]['voicing']
        choices=['0121','1012','1210','2101']
        raw=np.array([weights['contour'][k] for k in choices])
        p=raw/sum(raw)
        if previous:p=.5*p+.5*np.array([k==previous for k in choices])
        p*=np.array([grip[int(k[0])]!=prior_pitch for k in choices])
        p/=sum(p)
        assert np.allclose(p,x['conditional'],atol=1e-12,rtol=0) and x['previous']==previous
        draw=np.random.default_rng([seed,j,54119]).random()
        shape=choices[np.searchsorted(p.cumsum(),draw)]
        assert shape==x['shape'] and draw==x['draw']
        a,b=r['slots'][j]['a'],r['slots'][j]['b']
        actual=[m for t,u,m,h in keys(r['physical']['rows']) if h==2 and a<=t<b]
        ranks=''.join(str(grip.index(m)) for m in actual)
        assert ranks==log['ranks'] and ranks==(shape*len(actual))[:len(actual)]
        selected[shape]+=1
        if previous:
            selected['changes']+=1
            selected['same']+=shape==previous
        previous=ranks[-4:]
        prior_pitch=actual[-1]
    return selected

def main():
    stem=Path(sys.argv[1]).name
    rows=json.loads(gzip.decompress((OUT/(stem+'.json.gz')).read_bytes()))['rows']
    jobs=json.loads((HERE/'panel.json').read_text())
    weights=json.loads((PRE/'round054/rhythm/rhythm54.json').read_bytes())
    assert weights==json.loads((OUT.parent/stem/'r054/rhythm54.json').read_bytes())
    plain={}
    changes=[]
    selected=Counter()
    for r in rows:
        k=r['index'],r['route']
        if r['arm']=='plain':plain[k]=r
        if not r.get('flow'):continue
        changes.append(delta(plain[k],r))
        if r['trace']['roll']['mode']=='wave':
            selected.update(wave(r,jobs[k[0]]['jobs'][k[1]]['seed'],weights))
    def summary(xs):
        fields=('bass_ticks','bass_release','other_left','left_pitches','beyond_order','beyond_multiset',
                'old_binds','old_destinations_no_longer_struck','outside_binds','new_binds','new_missing',
                'crossing','same_crossing')
        return dict(n=len(xs),**{k:sum(x[k] for x in xs) for k in fields},
            changed_grip=sum(bool(x['changed_posture']) for x in xs),
            jobs_with_lost_bind=sum(bool(x['old_destinations_no_longer_struck']) for x in xs),
            **{k:[round(float(np.quantile([x[k] for x in xs],f)),2) for f in (0,.5,1)]
               for k in ('duration_ms','bass_largest_lift_ms','offset_ms')})
    result=dict(all=summary(changes),ordinary=[x for x in changes if x['arm']=='ordinary'],
                waves=selected,forcedwave=summary([x for x in changes if x['arm']=='wave']))
    (OUT/(stem+'-effects.json')).write_text(json.dumps(changes,indent=1)+'\n')
    (HERE/(stem+'-effects.json')).write_text(json.dumps(result,indent=1)+'\n')
    print(result)

if __name__=='__main__':main()
