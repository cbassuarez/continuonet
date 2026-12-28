"""Native opening position test. No changes to reader files or issued notes."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

for env in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[env]='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from paired_third_cases import KEYS
from portable_stream import R167,ZIP167
import portable_check as port

OUT=HERE.parents[1]/'local/instrument_practice/position167'
POSITIONS=('fifth','root','third')


def inputs():
    rows=[]
    for seed in range(74040,74080):
        d,k=divmod(seed-74040,10)
        key,root,I,_,IV,V,_=KEYS[k]
        # In minor, the subdominant is unaltered and the dominant is raised.
        width=(3,4,6,8)[d]
        meter=('3/4','4/4','3/2','4/4')[d]
        bpm=(48,60,74,97)[d]+((k*3+d)%9)-4
        n=2+((k+d)%3)
        unit=(1.5,2,3,2)[d]
        written=I+(':53' if (d+k)%2 else '')+'*'+str(width)
        bar=2*unit
        bass=' | '.join([written]*n+[f'{IV}*{unit:g} {V}*{unit:g}',f'{I}*{bar:g}'])
        roles=dict(root=root,third=(root+(3 if key.endswith('m') else 4))%12,fifth=(root+7)%12)
        for level in (25,50,75,100):
            cfg=dict(text=bass,key=key,meter=meter,bpm=bpm,seed=seed,florid=level/100,
                     passes=1,timing='micro',closing='key',style='air',instrument='harpsichord',
                     school='diruta',light=[])
            rows.append(dict(name=f'{seed}-{level}',cfg=cfg,n=n,roles=roles))
    assert len({r['cfg']['text'] for r in rows})==40
    return rows


def order(bass,third):
    return dict(fifth=(bass+7,bass+12,bass+12+third),root=(bass+12,bass+12+third,bass+19),
                third=(bass+12+third,bass+19,bass+24))


def eligible(base,test):
    n=test['n']
    sl=base['structure']
    b=sl[0]['b']
    choices=order(b,3 if test['cfg']['key'].endswith('m') else 4)
    assert len(sl)==n+3 and base['seed']==test['cfg']['seed']
    for s in sl[:n]:
        assert s['b']==b and not s['part'] and set(s['pcs'])==set(test['roles'].values())
    if any(s['voicing']!=sl[0]['voicing'] for s in sl[:n]):return {},'moving'
    if any(a['hand']=='R' and a['event']<n and a['m'] not in sl[0]['voicing'] for a in base['actions']):
        return {},'different notes'
    slot=next((k for k,v in choices.items() if v==tuple(sl[0]['voicing'])),None)
    if slot is None:return {},'other shape'
    return choices,slot


def request(base,cfg,n,grip):
    import decisions,play,reader
    from r063 import landing63
    from r071 import respond71
    path0,mask,perform,anchor=decisions.grip_path,landing63.constrain,play.perform,respond71.anchor
    wanted=[grip]*n+[tuple(base['structure'][n]['voicing'])]
    clock=[int(e['mpb']) for e in base['trajectory']]
    intents=[(e['action'],e['mode']) for e in base['trajectory']]
    def hold(i):
        forced=anchor(i)
        return forced if forced is not None else intents[i]
    def matched(*a,**kw):
        if kw.get('clock33') is None:kw['clock33']=clock
        return perform(*a,**kw)
    def draw(sl,home,seed,octaves=(),graph=None,excluded=None):
        path=path0(sl,home,seed,octaves,graph,excluded)
        if len(path)!=len(base['structure']) or not graph:raise ValueError('different path')
        grips,edges,initial=graph
        if any(g not in grips[j] for j,g in enumerate(wanted)):raise ValueError('outside vocabulary')
        path[:n+1]=wanted
        if initial[grips[0].index(grip)]<=0:raise ValueError('vetoed entrance')
        for i in range(n+1):
            l,r=path[i:i+2]
            if (edges[i][grips[i].index(l),grips[i+1].index(r)]<=0 or
                    decisions.constraint(sl[i],sl[i+1],l,r,sl[i+2])>=35):
                raise ValueError('vetoed edge')
        return path
    def constrain(i,mass,choices,old,right):
        keep=mask(i,mass,choices,old,right)
        for j in (i,i+1):
            if j>n:continue
            keep=keep and (old if j==i else right)==wanted[j]
            for z,g in enumerate(choices[j]):
                if g!=wanted[j]:
                    if j==i:mass[z,:]=0
                    else:mass[:,z]=0
        if mass.sum()<=0:raise ValueError('blocked continuation')
        return keep
    with reader._LOCK,patch.object(play,'perform',matched),patch.object(respond71,'anchor',hold),\
            patch.object(decisions,'grip_path',draw),patch.object(landing63,'constrain',constrain):
        return reader.chains(**cfg)


def compare(base,trial,n,grip):
    for key in ('bass','instrument','registration','length','key','expanded','seed','time_signature','bpm'):
        if base[key]!=trial[key]:return key
    for key in ('mpb','action','mode'):
        if [t[key] for t in base['trajectory']]!=[t[key] for t in trial['trajectory']]:return key
    for j,(s,t) in enumerate(zip(base['structure'],trial['structure'],strict=True)):
        if t!=(s if j>=n else dict(s,voicing=grip)):return 'structure'
    limit=round(960*base['structure'][n]['t'])
    def tail(x):
        return ([r for r in x['fingering']['assignments'] if r['hand']=='L' or r['tick']>=limit or r['end']>limit],
                [a for a in x['actions'] if a['hand']=='L' or a['event']>=n])
    if tail(base)!=tail(trial):return 'exit or bass'
    if any(a['m'] not in grip for a in trial['actions'] if a['hand']=='R' and a['event']<n):return 'pitch'
    def upper(x):
        return sorted((r['tick'],r['pitch']%12,r['end']) for r in x['fingering']['assignments']
                      if r['hand']=='R' and r['tick']<limit)
    return 'roles and ticks' if upper(base)==upper(trial) else 'new gesture'


def collect(result,n):
    import reader,record
    midi=reader.verified24(result)
    clock=record.clock(result)[1]
    return dict(midi=sha256(midi).hexdigest(),grips=[s['voicing'] for s in result['structure']],
                clock=[t['mpb'] for t in result['trajectory']],bass=[clock(t) for m,t,d,k in result['bass']],
                begin=0,end=clock(result['structure'][n]['t']),score=result['bass'],
                contacts=[dict(m=a['m'],on=clock(a['on']),off=clock(a['end']),hand=a['hand']) for a in result['actions']],
                fingers=result['fingering']['assignments'])


def run():
    OUT.mkdir(exist_ok=True)
    tests=inputs()
    encoded=json.dumps(tests,sort_keys=True,separators=(',',':')).encode()
    src=OUT/'requests.json'
    if src.exists():assert src.read_bytes()==encoded
    else:src.write_bytes(encoded)
    player,files,_,meta=port.build('167')
    assert meta['checkpoint']==R167 and sha256(files['player.zip']).hexdigest()==ZIP167
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,voice15
    refused=(ValueError,RuntimeError,AssertionError,voice15.Blocked)
    output=OUT/'trials'
    output.mkdir(exist_ok=True)
    code=sha256(Path(__file__).read_bytes()).hexdigest()
    reasons=Counter()
    for j,test in enumerate(tests):
        path=output/(test['name']+'.json')
        if path.exists():
            row=json.loads(path.read_bytes())
            assert row['test']==test and row['code']==code
        else:
            cfg,n=test['cfg'],test['n']
            row=dict(test=test,checkpoint=R167,archive=ZIP167,code=code,alternatives={})
            try:base=reader.chains(**cfg)
            except refused as e:row.update(reason='native refusal',error=str(e)[:180])
            else:
                choices,old=eligible(base,test)
                row.update(reason=old,base=collect(base,n))
                for label,g in choices.items():
                    if label==old:continue
                    try:trial=request(base,cfg,n,g)
                    except refused as e:
                        row['alternatives'][label]=dict(reason='declined',error=str(e)[:180])
                    else:
                        check=compare(base,trial,n,g)
                        row['alternatives'][label]=dict(reason=check,issued=collect(trial,n))
            path.write_text(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
        reasons[row['reason']]+=1
        reasons.update('trial '+v['reason'] for v in row['alternatives'].values())
        if j==0 or (j+1)%20==0:print(j+1,reasons,flush=True)


if __name__=='__main__':run()
