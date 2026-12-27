"""Identify exact contacts spanning two grips. Export aggregate diagnostics only."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grips import read,follow,inside,D,Counter,double,counts,flipped
import numpy as np
def role(m,rows):
    keys=[r[0]for r in rows]
    return 'lower'if m<min(keys)else 'upper'if m>max(keys)else 'middle'

def identities(r):
    a,b=r['source']
    held=set(b['held_rows'])
    earlier=held&set(a['held_rows'])
    newly=held&set(a['rows'])
    others=held-(earlier|newly)
    assert not earlier&newly
    assert all(t<b['first'] and e>=b['edge'] for m,t,e in held)
    fresh=set(a['rows'])-newly
    shared=a['keys']&b['keys']
    assert all(m not in shared for m,t,e in newly)
    old=[v for v in a['rows']if v in fresh]
    joint=earlier|newly
    repeated=[(t-e)/1000 for p,s,e in old for m,t,z in b['rows'] if p==m and
              not any(k==p for k,x,u in r.get('between',()))]
    moving=sorted(t for m,t,u in old)
    r=dict(r,direct_resets=repeated,stable=len(earlier),overlap=len(newly),entered=len(others),held_count=len(held),
           free_pair=bool(len(old)==2 and r['n2']==2),identical={m for m,t,e in old}==b['keys'],
           moving_width=(moving[1]-moving[0])/1000 if len(moving)==2 else None,
           moving_spacing=(b['first']-moving[0])/1000 if len(moving)==2 else None,
           move_up=len(old)==2 and old[1][0]>old[0][0] and b['kind']=='up' and old[1][1]-old[0][1]>=a['threshold'],
           two_up=a['kind']==b['kind']=='up',seam=(b['first']-a['last'])/1000,
           resets=[(t-e)/1000 for p,s,e in old for m,t,z in b['rows'] if p==m])
    r['strict']=bool(r['free_pair']and len(held)==len(joint)==1 and len(a['held_rows'])==len(earlier))
    if len(joint)==1:
        key,=joint
        r['position']=role(key[0],old)+'_'+role(key[0],b['rows']) if old else 'none'
        r['tail']=(key[2]-b['first'])/1000
    return r

def quartile(x):
    return [round(float(v),2)for v in np.quantile(x,[.1,.5,.9])] if len(x)>=5 else None

def observations(rows,full):
    stats=counts(rows)
    stats.update(dict(raised=sum(r['two_up']for r in rows),clean=sum(r['clean']for r in rows),
        direct_pair_resets=sum(len(r['direct_resets'])==2 for r in rows),
        old_contact=sum(bool(r['stable'])for r in rows),
        new_contact=sum(bool(r['overlap'])for r in rows),
        times=Counter(r['kind1']+'_'+r['kind2'] for r in rows),
        roles=Counter(r['position']for r in rows if 'position'in r),
        same_pair=sum(r['free_pair']and r['identical']for r in rows),
        same_held=sum(bool(r['free_pair']and r['identical']and r['strict'])for r in rows)))
    if full:
        stats.update(old_count=Counter(r['stable']for r in rows),overhang_count=Counter(r['overlap']for r in rows),
            arrived_later=Counter(r['entered']for r in rows),
            reset_50=sum(r['reset']for r in rows),
            strict_held=sum(r['strict']for r in rows),
            common=sum(r['shared']for r in rows),physical_carry=sum(r['carry']for r in rows),
            movement=Counter(r['movement']for r in rows),positions_held=Counter(r['position']for r in rows if r['strict']),
            sizes=Counter(str(r['n1'])+str(r['n2'])for r in rows),
            quick=sum(210<=r['gap']<=520 for r in rows),
            repeated_held_up=sum(bool(r['strict']and r['identical']and r['move_up'])for r in rows))
    for key in ('gap','seam','width1','width2','moving_width','moving_spacing','tail'):
        vals=[r[key]for r in rows if r.get(key)is not None]
        if len(vals)>=5:stats[key]=quartile(vals)
    v=[x for r in rows for x in r['direct_resets']]
    stats['reset']=dict(n=len(v),quantiles=quartile(v)if len(rows)>=5 else None)
    return stats

def cohorts(rows):
    for label,pred in (
            ('all_up',lambda r:r['two_up']),
            ('dyad',lambda r:r['n1']==r['n2']==2),
            ('dyad_up',lambda r:r['n1']==r['n2']==2 and r['two_up']),
            ('dyad_repeat',lambda r:r['n1']==r['n2']==2 and r['identical']),
            ('dyad_repeat_up',lambda r:r['n1']==r['n2']==2 and r['identical'] and r['two_up']),
            ('moving_repeat',lambda r:r['free_pair']and r['identical']),
            ('pre_partner',lambda r:r['free_pair']and r['stable']),
            ('pre_single',lambda r:r['strict']and r['stable']),
            ('first_single',lambda r:r['strict']and r['overlap']),
            ('first_repeated',lambda r:r['strict']and r['overlap']and r['identical']),
            ('stationary_up',lambda r:r['strict']and r['two_up']),
            ('stationary_moving_up',lambda r:r['strict']and r['move_up']),
            ('stationary_exact',lambda r:r['strict']and r['identical']and r['clean'] and r['reset']and 210<=r['gap']<=760),
            ('stationary_quick',lambda r:r['strict']and r['identical']and r['clean'] and r['reset']and 210<=r['gap']<=520)):
        yield label,[r for r in rows if pred(r)]

def report(data):
    rows=list(map(identities,data))
    result={}
    for label,subset in cohorts(rows):
        a=observations(subset,True)
        if label in ('all_up','dyad','dyad_repeat','moving_repeat','pre_single','first_repeated','stationary_up'):
            a['omitting']={}
            for w in range(1,6):
                group=[r for r in subset if r['tag'][0]!=w]
                v=observations(group,False)
                a['omitting'][w]={k:v.get(k)for k in ('n','people','positions','raised','old_contact','new_contact','same_held',
                    'gap','width1','width2','seam','moving_width','moving_spacing','reset')}
        result[label]=a
    return result

def sensitive(data):
    rows=list(map(identities,data))
    return {k:dict(n=len(v),ups=sum(r['two_up'] for r in v),
        moving_ups=sum(r['move_up']for r in v)) for k,v in cohorts(rows)}
def main():
    parts=read()
    adjacent=follow(parts)[0]
    within=inside(parts)[0]
    results=dict(adjacent=report(adjacent),inside=report(within),
        sensitivity=dict(adjacent_anticipation=sensitive(follow(parts,anticipate=True)[0]),
                         adjacent_24=sensitive(follow(parts,threshold=24000)[0]),inside_24=sensitive(inside(parts,24000)[0])))
    (D/'partner.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')
    for side in ('inside','adjacent'):
        for k in ('all_up','dyad_repeat','pre_single','first_repeated','stationary_exact','stationary_up'):
            s=results[side][k]
            print(side,k,s['n'],s['raised'],s['same_held'],s['roles'],s['reset'])
    print({k:v['stationary_exact']for k,v in results['sensitivity'].items()})
if __name__=='__main__':main()
