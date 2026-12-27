"""Recheck the sealed candidate against all frozen schedules and individual requests."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from pathlib import Path
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,LOCAL,digest,fingerprint,encode,checked,init,source,inspect
from summarize import observations
from validate import PINS,OBS,save


def verify(p,job,old,action=None):
    import reader
    data=reader.verified38(p)
    raw=source(p,data)
    assert p['round024']['model']=='R038'
    assert old['clock']==fingerprint(raw[1])
    assert old['structure']==fingerprint(p['structure'])
    assert old['registration']==fingerprint(p['registration'])
    assert old['omit']==list(p['round024']['omit'])
    assert old['left']==fingerprint([r for r in p['fingering']['assignments'] if r['track']!=2])
    assert digest(data)==(action['midi'] if action else old['midi'])
    assert fingerprint(p['fingering']['assignments'])==(action['assignments'] if action else old['fingers'])
    current=inspect(job,p,raw)
    if action:
        assert all(not r['errors'] for r in current)
    else:
        for before,after in zip(old['slots'],current,strict=True):
            assert all(before[k]==v for k,v in after.items())
    return raw


def one(job,old,baseline,before,position,site):
    import reader
    from r024.physical.physical24 import analyze
    i=position['slot']
    q=reader.chains(**job['cfg'],answer=i)
    trace=q['round024']['answer38']
    planned=sorted(site['options'],key=lambda o:-o['scores']['byte']) if site else []
    first=next((k for k,o in enumerate(planned) if o['ok']),None)
    status='played' if first is not None else 'declined'
    calls=(first+1) if first is not None else len(planned)
    assert trace['reference']==old['midi'] and trace['rank']=='byte' and trace['requested']==i
    assert trace['status']==status,(status,trace)
    assert len(trace['attempts'])==calls,(calls,trace['attempts'])
    for log,expected in zip(trace['attempts'],planned[:calls],strict=True):
        assert [log['role'],log['direction']]==expected['route']
        assert abs(log['score']-expected['scores']['byte'])<1e-12
    ret=dict(slot=i,status=status,calls=calls,clause=position['clause'],source=position['source'])
    if status=='declined':
        verify(q,job,old)
        assert baseline['actions']==q['actions']
        return ret
    goal=planned[first]
    route,=[a for a in position['attempts'] if [a['role'],a['sign']]==goal['route']]
    assert route['adjacent'] and trace['sha256']==goal['midi']==route['midi']
    raw=verify(q,job,old,route)
    assert not analyze(q,raw)['summary']['unresolved_exact']
    assert not q['counterpoint']['parallels'] and not q['counterpoint']['unprepared']
    orig=set(before[0])
    now=set(raw[0])
    extra=sorted(now-orig)
    host,=orig-now
    assert [list(n[:3]) for n in extra]==route['notes'] and all(n[-1]==2 for n in extra)
    assert (extra[0][0],extra[2][1],extra[0][2],2)==host
    def keys(piece):
        return {(n['tick'],n['end'],n['pitch'],n['track']):n for n in piece['fingering']['assignments']}
    prev,new=keys(baseline),keys(q)
    assert all(prev[k]==new[k] for k in orig&now)
    f,h=route['fingers']
    assert h==f+route['sign'] and f==prev[host]['finger']
    assert [new[k]['finger'] for k in extra]==[f,h,f]
    assert all('transfer' not in n for n in [prev[host],*[new[k] for k in extra]])
    actual=reader.performance(q)['contacts']
    contact=[n for n in actual if (n['start'],n['stop'],n['pitch'],n['track']) in extra]
    v='v'+str(q['structure'][i]['voicing'].index(host[2]))
    assert len(contact)==3 and all(n['line']['voices']==[v] for n in contact)
    return dict(ret,voice=v,midi=route['midi'],choice=goal['route'],host=host,fingers=route['fingers'])


def replay(payload):
    import reader
    job,old,sites=payload
    rec=dict(index=old['index'],slots=[])
    try:
        p=reader.chains(**job['cfg'])
        before=verify(p,job,old)
        assert 'answer38' not in p['round024']
        rec['midi']=old['midi']
    except Exception:
        rec['error']=traceback.format_exc()
        return rec
    for r in old['slots']:
        try:obs=one(job,old,p,before,r,sites.get(r['slot']))
        except Exception:obs=dict(slot=r['slot'],error=traceback.format_exc())
        rec['slots'].append(obs)
    return rec


def main():
    player=Path(sys.argv[1]).resolve()
    tasks,rows,pins=observations()
    assert pins['observations']==OBS and all('midi' in r for r in rows)
    ranks=json.loads((HERE/'ranking.json').read_bytes())
    estimated=json.loads(checked(LOCAL/'predictions.json',ranks['pins']['predictions']))
    for name,h in PINS.items():
        if name.startswith('rank38.'):checked(player/'r038/learning'/name,h)
    sites={(s['index'],s['slot']):s for s in estimated['sites']}
    payloads=[(job,r,{j:s for (i,j),s in sites.items() if i==r['index']}) for job,r in zip(tasks,rows,strict=True)]
    out=[]
    failures=[]
    with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(player,)) as pool:
        for i,item in enumerate(pool.map(replay,payloads)):
            assert i==item['index']
            for o in [item,*item['slots']]:
                if 'error' in o:
                    failures.append(dict(index=i,slot=o.get('slot'),incomplete=[x['slot'] for x in rows[i]['slots'] if x['errors']],error=o['error']))
                    if len(failures)<=3:print(failures[-1],flush=True)
            out.append(item)
            if (i+1)%8==0:print('checked',i+1,'errors',len(failures),flush=True)
    slots=[s for row in out for s in row['slots'] if 'error' not in s]
    played=[s for s in slots if s['status']=='played']
    counters=dict(ordinary=sum('midi' in row for row in out),verified=len(slots),played=len(played),
                  declined=len(slots)-len(played),calls=sum(s['calls'] for s in slots),
                  by_voice=Counter(s['voice'] for s in played),
                  by_direction=Counter('up' if s['choice'][1]>0 else 'down' for s in played),
                  routes=Counter(str(s['choice']) for s in played),
                  by_degree=Counter(rows[r['index']]['degree'] for r in out for s in r['slots'] if s.get('status')=='played'),
                  by_instrument=Counter(rows[r['index']]['instrument'] for r in out for s in r['slots'] if s.get('status')=='played'),
                  by_clause=Counter(s['clause'] for s in played),by_source=Counter(s['source'] for s in played))
    raw=encode(out)
    archive=digest(player.with_suffix('.zip').read_bytes())
    path=LOCAL/(player.name+'.json')
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    save(HERE/(player.name+'.json'),dict(player=player.name,archive=archive,results=digest(raw),
         script=digest(Path(__file__).read_bytes()),ranking=digest((HERE/'ranking.json').read_bytes()),
         summary=counters,failures=failures))
    print(counters)
    assert not failures and len(played)==87 and len(slots)==240 and counters['calls']==110


if __name__=='__main__':
    main()
