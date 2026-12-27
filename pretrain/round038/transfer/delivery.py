"""Same 336 native calls after the tuning refresh, with independent per-key frequency checks."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,LOCAL,digest,encode,fingerprint,checked,init
from validate import OBS,PINS,save
from summarize import observations
import candidate


def replay(payload):
    from instrument import render
    from r022.movement import movement22
    original=candidate.verify
    metadata=[]
    def extra(p,job,old,action=None):
        raw=original(p,job,old,action)
        pitches={m for a,b,m,h in raw[0]}
        tuning=p['temperament']
        assert {int(k) for k in tuning['target_hz']}==pitches
        assert fingerprint(tuning)==fingerprint(render.tuning(pitches))
        if action:
            assert fingerprint(p['round024']['movement'])==fingerprint(movement22.trace(p,model='recent',quantized=False))
            trace=p['round024']['answer38']
            i=trace['slot']
            line=p['voicelines'][i]
            s=p['structure'][i]
            t,z=[round(960*v) for v in (s['t'],s['t']+s['d'])]
            fresh=sorted([m,a,min(b,z)] for a,b,m,h in raw[0] if h==2 and t<=a<z)
            assert line.get('heard20',{}).get('attacks')==len(fresh)
            assert sorted(list(n) for part in line['strikes'] for n in part)==fresh
            assert [list(n) for n in line['strikes'][line['rank']]]==[[m,a,b] for a,b,m in action['notes']]
            third=(s['degrees'][3]-s['b'])%12
            assert not any(h==2 and a<z and b>t and (m-s['b'])%12==7-third for a,b,m,h in raw[0])
        metadata.append((action is not None,pitches))
        return raw
    # Wrap the external checker only. No modifications to the reader, scorer or decisions.
    with patch.object(candidate,'verify',extra):
        response=candidate.replay(payload)
    response['tuning_checks']=len(metadata)
    if metadata:
        response['new_pitches']=sum(bool(keys-metadata[0][1]) for changed,keys in metadata if changed)
    return response


def main():
    player=Path(sys.argv[1]).resolve()
    base=HERE/'candidate.py'
    checked(base,'f507f9d183cfe739f207a86797558e6a2137f994ed5d6b1d7a57e25813e2989a')
    tasks,rows,pins=observations()
    assert pins['observations']==OBS
    ranking=HERE/'ranking.json'
    ranks=json.loads(checked(ranking,'29ccef414fbc9d6675e5317ca7822cd902590e2763bfd175cac4c8d76c6f027d'))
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
                    failures.append(dict(index=i,slot=o.get('slot'),incomplete=[
                        x['slot'] for x in rows[i]['slots'] if x['errors']],error=o['error']))
                    if len(failures)<=3:print(failures[-1],flush=True)
            out.append(item)
            if (i+1)%8==0:print('checked',i+1,'errors',len(failures),flush=True)
    slots=[s for row in out for s in row['slots'] if 'error' not in s]
    played=[s for s in slots if s['status']=='played']
    counters=dict(ordinary=sum('midi' in row for row in out),verified=len(slots),played=len(played),
                  declined=len(slots)-len(played),calls=sum(s['calls'] for s in slots),
                  tuning_checks=sum(r['tuning_checks'] for r in out),
                  new_pitches=sum(r.get('new_pitches',0) for r in out),
                  by_voice=Counter(s['voice'] for s in played),
                  by_direction=Counter('up' if s['choice'][1]>0 else 'down' for s in played),
                  routes=Counter(str(s['choice']) for s in played),
                  by_degree=Counter(rows[r['index']]['degree'] for r in out for s in r['slots'] if s.get('status')=='played'),
                  by_instrument=Counter(rows[r['index']]['instrument'] for r in out for s in r['slots'] if s.get('status')=='played'),
                  by_clause=Counter(s['clause'] for s in played),by_source=Counter(s['source'] for s in played))
    raw=encode(out)
    path=LOCAL/(player.name+'.json')
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    save(HERE/(player.name+'.json'),dict(player=player.name,archive=digest(player.with_suffix('.zip').read_bytes()),
         results=digest(raw),script=digest(Path(__file__).read_bytes()),checker=digest(base.read_bytes()),
         ranking=digest(ranking.read_bytes()),summary=counters,failures=failures,
         incomplete={r['index']:[o['slot'] for o in r['slots'] if o['errors']] for r in rows if not r['clean']}))
    print(counters)
    assert not failures and len(played)==87 and len(slots)==240 and counters['calls']==110
    assert counters['tuning_checks']==336


if __name__=='__main__':
    main()
