"""Recover clock-native activity, free events and holds before measuring the new arm."""
from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read51 import HERE,OUT,PRE,BASE,ARCHIVE,LOCK,jobs,encode,fp,sha,keys
from evidence import observations
sys.path.insert(0,str(PRE/'round043/transfer'))
from audit import join
BASELINE='75481c6aecefba2635cd9f959158050327a3b5c277055c9f774669682ea8e1c9'
ENTRY=('free','plain','ornament')


def read(name=BASE.name,pin=ARCHIVE):
    raw=(OUT/(name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['archive']==pin and doc['plan']==LOCK and doc['method']==sha((HERE/'read51.py').read_bytes())
    if name==BASE.name:assert sha(raw)==BASELINE
    return doc['rows'],sha(raw)


def heard(p,meter):
    q=p['physical']
    h=observations(dict(contacts=q['rows'],clock=q['tempo'],structure=p['structure']),len(p['seen']),meter)
    for source,r in zip(p['seen'],h,strict=True):
        assert source['written']==r['written'] and max(abs(a-b) for a,b in zip(source['x'],r['x'],strict=True))<1.e-9
    return h


def obligations(job,p):
    n=job['width']
    degree='V' if '85#3' in job['jobs'][0]['text'] or '85n3' in job['jobs'][0]['text'] else 'v'
    slots=([n-2,2*n-2] if p['mode']=='whole' else [n-2]) if ':763' in job['jobs'][0]['text'] else []
    assert slots==sorted(map(int,p['by_join']))
    rec=dict(p,rows=p['physical']['rows'],tempo=p['physical']['tempo'])
    return [join(dict(degree=degree),dict(root=p['structure'][i]['degrees']['7'],approaches=slots),rec,i) for i in slots]


def inspect(index,job,raw):
    n=job['width']
    assert raw['index']==index
    cfg=job['jobs'][0]
    result=dict(index=index,route=job['route'],line=job['line'],width=n,board=cfg['instrument'],meter=cfg['meter'])
    if raw.get('error'):return dict(result,error=raw['error'],status='error')
    if raw['stages'][-1]['status']!='played':
        return dict(result,status=raw['stages'][-1]['status'],reason=raw['stages'][-1]['reason'],stage=len(raw['stages']))
    history=[]
    joins=[]
    assert len(raw['stages'])==len(job['jobs'])
    for stage in raw['stages']:
        history.extend(heard(stage,cfg['meter']))
        joins.extend(obligations(job,stage))
    assert len(history)==2*n+1
    p=raw['stages'][-1]
    start=n if job['route']=='whole' else 0
    end=start+n
    opening=[r['written'] for r in history[:n]]
    returning=[r['written'] for r in history[n:2*n]]
    draws=[]
    for j in range(start,end):
        if p['lines'][j].get('draw42') is not None:draws.append(j)
    observed=sorted(int(k) for k in p['observed'] if start<=int(k)<end)
    free=[]
    for j in observed:
        if (set(p['protected']).intersection([j-1,j,j+1]) or j in p['omit'] or p['lines'][j].get('prior')):continue
        draw=p['observed'][str(j)]
        choice=max(range(3),key=draw.__getitem__)
        if ENTRY[choice]!=p['lines'][j].get('entry14'):continue
        local=j-start
        depth=min(16,n+local)
        free.append(dict(event=j,local=local,entry=ENTRY[choice],depth=depth,draw_logged=j in draws,
             written=opening[local]==returning[local],prefix=opening[:local+1]==returning[:local+1],
             preceding_cycle=n if n==8 else None,original_draw=draw))
    log=p['memory'].get('memory42',{})
    return dict(result,status='played',all_written=opening==returning,observed=observed,native_draws=draws,
              free=free,decision=log.get('status','none'),offers=log.get('offers',[]),attempts=log.get('attempts',[]),
              joins=len(joins),held=sum(bool(v['held']) for v in joins),complete=sum(v['ok'] for v in joins),
              support80=sum(v['ms80'] for v in joins),judged=all(z['judge']=='accepted' for z in raw['stages']),
              dirty=any(z['counterpoint']['parallels'] or z['counterpoint']['unprepared'] for z in raw['stages']),
              stream_rejections=sum(len(z['timing'].get('refusals',[])) for z in raw['stages']),
              held_promises=len(p['timing'].get('resolved',[])),midi=p['midi'],emitted=fp(p['physical']))


def totals(rows):
    played=[r for r in rows if r['status']=='played']
    free=[z for r in played for z in r['free']]
    valid=[x for x in free if x['prefix']]
    return dict(jobs=len(rows),played=len(played),judged=sum(r['judged'] for r in played),
        written_cycles=sum(r['all_written'] for r in played),entry_rows=sum(len(r['observed']) for r in played),
        draws=sum(len(r['native_draws']) for r in played),free=len(free),exact_prefix=len(valid),
        depth8=sum(x['depth']>=8 for x in valid),exact_jobs=sum(any(x['prefix'] for x in r['free']) for r in played),
        offers=sum(len(r['offers']) for r in played),attempts=sum(len(r['attempts']) for r in played),
        choices=Counter(r['decision'] for r in played),**{k:sum(r[k] for r in played)
         for k in ('joins','held','complete','support80','dirty','stream_rejections','held_promises')})


def report(name=BASE.name,pin=ARCHIVE):
    rows,digest=read(name,pin)
    data=[inspect(i,j,r) for i,(j,r) in enumerate(zip(jobs(),rows,strict=True))]
    if name==BASE.name:
        for r in data:
            if r['status']!='played':continue
            assert not set(r['native_draws'])-set(r['observed'])
            assert {x['event'] for x in r['offers']}=={f['event'] for f in r['free'] if f['written'] and r['width']==8}
    doc=dict(archive=pin,capture=digest,method=sha(Path(__file__).read_bytes()),totals=totals(data),
       by_width={str(n):totals([r for r in data if r['width']==n]) for n in sorted(set(r['width'] for r in data))},
       by_route={mode:totals([r for r in data if r['route']==mode]) for mode in ('whole','stream')},
       failed=[r for r in data if r['status']!='played'])
    print(name,doc['totals'])
    print('width, exact, depth≥8, offers',[(k,r['exact_prefix'],r['depth8'],r['offers']) for k,r in doc['by_width'].items()])
    (OUT/(name+'-detail.json')).write_bytes(encode(data))
    (HERE/(name+'.json')).write_text(json.dumps(doc,indent=1)+'\n')
    return doc,data


if __name__=='__main__':report(*sys.argv[1:])
