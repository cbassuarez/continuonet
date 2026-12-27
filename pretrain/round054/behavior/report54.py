"""Measure committed schedule changes independently from provisional openings."""
from pathlib import Path
from collections import Counter
import json,sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry import read,SOURCE
from read54 import HERE,PRE,OUT,PLAYER,ZIP,panel,fp,encode,digest,fixed33
sys.path.insert(0,str(PRE/'round043/transfer'))
import audit


def checks(job,q):
    n=job['width']
    idx=[] if job['degree'] is None else [i for i in (n-2,2*n-2) if i+1<len(q['structure'])]
    assert sorted(map(int,q['by_join']))==idx
    results=[audit.join(job,dict(approaches=idx,root=q['structure'][k]['degrees']['7']),q,k) for k in idx]
    return dict(joins=len(idx),held=sum(int(x['ok']) for x in results),support80=sum(int(x['ms80']) for x in results))


def delta(a,b):
    assert len(a['structure'])==len(b['structure'])
    assert [[s[k] for k in ('b','t','d','text','meter') if k in s] for s in a['structure']]==[
             [s[k] for k in ('b','t','d','text','meter') if k in s] for s in b['structure']]
    def same(field):return a[field]==b[field]
    def differ(fn):return fn(a)!=fn(b)
    def notes(r):return (r['tick'],r['end'],r['pitch'],r['track'])
    def subset(q,fn,key):return sorted(key(r) for r in q['rows'] if fn(r))
    left=lambda r:r['track']!=2
    right=lambda r:r['track']==2
    tick=round(a['structure'][-1]['t']*960)
    protected=set(a['protected'])|set(b['protected'])
    spans=[(round(s['t']*960),round((s['t']+s['d'])*960)) for i,s in enumerate(a['structure']) if i in protected]
    frozen=lambda r:any(r['tick']<end and r['end']>start for start,end in spans)
    act=lambda p:[r['x'][0] for r in p['observed']]
    played=differ(lambda p:subset(p,lambda r:True,notes))
    events=differ(lambda p:subset(p,right,lambda r: (r['tick'],r['end'])))
    isolated=played and same('tempo') and same('registration') and same('structure') and not differ(
       lambda p:subset(p,lambda r:True,lambda r:encode({k:v for k,v in r.items() if k!='tick' or left(r)})))
    return dict(midi=not same('midi'),contacts=played,upper_times=events,
           finger_assignment=differ(lambda p:subset(p,lambda r:True,encode)),clock=not same('tempo'),
           registration=not same('registration'),voicing=not same('structure'),
           left=differ(lambda p:subset(p,left,notes)),bass=differ(lambda p:subset(p,lambda r:r['track']==0,notes)),
           upper_onset_only=isolated,finish=differ(lambda p:subset(p,lambda r:r['tick']>=tick,notes)),
           protected=differ(lambda p:subset(p,frozen,notes)),active=act(a)!=act(b),
           join_pause=a['info'].get('pause_ms')!=b['info'].get('pause_ms'),
           attack_delta=sum(right(r) for r in b['rows'])-sum(right(r) for r in a['rows']))


def profile(job,route,x,plain,style):
    from r033 import music33
    from r033.pulse33 import canonical
    label=job['styles'][1-job['styles'].index(style)]
    meter=job['whole']['meter']
    result=[]
    for k,v in enumerate(x['lines']):
        if 'pulse33' not in v:continue
        a=v['pulse33']
        s=x['structure'][k]
        low,high=round(s['t']*960),round((s['t']+s['d'])*960)
        def hits(q):return sorted([r['tick'],r['pitch'],r['end']] for r in q['rows'] if r['track']==2 and low<=r['tick']<high)
        y=hits(x)
        z=hits(plain)
        plan=music33.forecast((meter,canonical(label,meter),'full'),job[route]['seed'],k,a['position'],a['previous'])
        def contrast(q):return q['phase'],bool(q['third'] and q['phase'] and len(a['before'])==3 and not (meter=='3/4' and q['phase']==3))
        confirmed=k not in x['check']['unconfirmed']
        assert (k in x['check']['opened'] or k in x['check']['compact'])==confirmed
        result.append(dict(event=k,label=style,long=a['long'],phase=a['phase'],confirmed=confirmed,opened=k in x['check']['opened'],
            cadence=k in x['protected'],pitch_time_match=[r[:2] for r in y]==[r[:2] for r in a['proposed']],
            release_match=y==a['proposed'],triple=k in x['check']['triples'],history=a['previous'],
            raw_flip=contrast(plan)!=contrast(a),previous_unchanged=z==y,natural=len(z),diagnostic=len(y)))
    return result


def summary(rows):
    fields=next(iter(rows))['delta']
    agg={k:sum(r['delta'][k] for r in rows) for k in fields}
    return dict(pairs=len(rows),**agg,upper_time_ceiling=(len(rows)+agg['upper_times'])/(2*len(rows)))


def summarize_probes(raw):
    return dict(marks=len(raw),long=sum(x['long'] for x in raw),first=sum(not x['event'] for x in raw),
        delayed=sum(x['opened'] for x in raw),triples=sum(x['triple'] for x in raw),
        compact=sum(x['confirmed'] and not x['phase'] for x in raw),unconfirmed=sum(not x['confirmed'] for x in raw),
        compact_long_changes=sum(x['long'] and not x['phase'] and not x['previous_unchanged'] for x in raw),
        compact_long_ordinary=sum(x['natural'] for x in raw if x['long'] and not x['phase']),
        compact_long_dance=sum(x['diagnostic'] for x in raw if x['long'] and not x['phase']),
        stale_onset=sum(not x['pitch_time_match'] for x in raw),stale_release=sum(not x['release_match'] and x['pitch_time_match'] for x in raw),
        title_flip=sum(x['raw_flip'] for x in raw),protected=sum(x['cadence'] for x in raw))


def main():
    contexts=panel()
    raw=read()
    fixed33.init(PLAYER)
    pairs=[]
    events=[]
    arms=[]
    for i,(job,q) in enumerate(zip(contexts,raw,strict=True)):
        assert q['lead']['status']=='played'
        sig=job['whole']['meter']
        for route in ('whole','returning'):
            common=dict(index=i,meter=sig,route=route)
            g=q[route]
            for kind in ('ordinary','dance'):
                a,b=[g[kind][k] for k in job['styles']]
                assert all(x['status']=='played' and x['judge']=='accepted' for x in [a,b])
                if route=='returning':
                    assert a['info']['before']==b['info']['before']==q['lead']['info']['digest']
                pairs.append(dict(common,kind=kind,label='pair',delta=delta(a,b)))
            for style in job['styles']:
                a,b=[g[kind][style] for kind in ('ordinary','dance')]
                pairs.append(dict(common,kind='enable',label=style,delta=delta(a,b)))
                for kind in ('ordinary','dance'):
                    x=g[kind][style]
                    touch=checks(job,x)
                    arms.append(dict(common,kind=kind,**touch,resolved=len(x['info'].get('resolved',[])),
                              attempts=len(x['info'].get('refusals',[])),pause=int(bool(x['info'].get('pause_ms')))))
                events.extend(dict(common,**z) for z in profile(job,route,b,a,style))
    def split(rows,f):
        out={}
        for route in ('whole','returning'):
            out[route]={}
            for meter in ('3/4','6/8'):
                out[route][meter]=f([r for r in rows if r['route']==route and r['meter']==meter])
        return out
    def aggregate(data):
        return {k:split([r for r in data if r['kind']==k],summary) for k in ('ordinary','dance','enable')}
    def touches(x):
        return {k:sum(v[k] for v in x) for k in ('joins','held','support80','resolved','attempts','pause')}
    result=dict(archive=ZIP,capture=SOURCE,script=digest(Path(__file__).read_bytes()),counts=aggregate(pairs),
               logs=split(events,summarize_probes),all_logs=summarize_probes(events),
               physical={k:split([r for r in arms if r['kind']==k],touches) for k in ('ordinary','dance')})
    (HERE/'result.json').write_text(json.dumps(result,indent=1)+'\n')
    (OUT/'sites.json').write_bytes(encode(events))
    with (HERE/'pairs.csv').open('w') as f:
        wr=csv.DictWriter(f,fieldnames=['index','meter','route','kind','label',*pairs[0]['delta']],lineterminator='\n')
        wr.writeheader()
        for row in pairs:
            v=row.pop('delta')
            wr.writerow(dict(row,**v))
    print(result['counts']['dance'])
    print(result['counts']['enable'])
    print(result['all_logs'],result['physical'])


if __name__=='__main__':main()
