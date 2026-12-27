"""Paired ordinary reader runs on every exposed score, including unchanged cases."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from hashlib import sha256
from collections import Counter
import gzip,json,os,pickle,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'local/round040'
PLAYERS=[ROOT/'local/round039/player-4229d35dfbfe',WORK/'player-bde17aab1ec4']
ARCHIVE='3eac4387a24716b788807428c470fc25ec4f57c167b626b1d2fac4d9383d8940'
sys.path.insert(0,str(HERE.parent))
from round039.replay import read,digest,init
from round040.intent.save import jobs

def pair(task):
    index,(panel,j,job,midi,_) = task
    dest=WORK/'intent'/f'{panel}-{j:02d}.pkl.gz'
    assert dest.name==index['path'] and digest(dest)==index['digest']
    # Trusted local snapshots from intent/save.py only.
    with gzip.open(dest) as stream:data=pickle.load(stream)
    assert data['cfg']==job['cfg'] and sha256(data['final_midi']).hexdigest()==midi==index['final']
    return data

def tasks():
    assert __debug__ and digest(PLAYERS[1].with_suffix('.zip'))==ARCHIVE
    return list(zip(read(WORK/'intent/index.json')['results'],jobs(),strict=True))

def run(task):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r024.ledger24 import fingerprint
    from r024.physical.physical24 import analyze
    from instrument import render
    d=pair(task)
    p=d['final']
    q=reader.chains(**d['cfg'])
    midi=reader.verified40(q)
    old=p['round024']
    tr=q['round024']
    assert tr['model']=='R040'
    for k in ('structure','bass','expanded','meter','instrument','registration','seed','key','counterpoint'):
        assert q[k]==p[k]
    for k in ('ground28','omit'):assert old[k]==tr[k]
    raw=keyaudit.decode(midi)
    assert raw[1:]==keyaudit.decode(d['final_midi'])[1:]
    prior=p['fingering']['assignments']
    current=q['fingering']['assignments']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,current)
    assert mr09.verify(q,raw)==q['mr09']['joined']
    notes,tempi,ppq=raw
    assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in current)==notes
    assert ppq==960 and notes==sorted((round(n['on']*960),round(n['end']*960),n['m'],
        0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in q['actions'])
    assert q['temperament']==render.tuning(n['m'] for n in q['actions'])
    change=tr.get('return40')
    record=dict(panel=d['panel'],index=d['index'],midi=tr['sha256'],fingers=fingerprint(current),
                design=d['design'],degree=d['degree'],changed=bool(change))
    if not change:
        assert midi==d['final_midi'] and prior==current and p['actions']==q['actions']
        return record
    assert midi!=d['final_midi'] and change['reference']==old['sha256']
    join29.complete(q,join29.sevenths(q,None),current)
    assert not analyze(q,raw)['summary']['unresolved_exact']
    r=change['route']
    i=r['slot']
    s=q['structure'][i]
    original=d['source']['voicelines'][i]['strikes'][r['source_rank']]
    actual=q['voicelines'][i]['strikes'][r['rank']]
    assert list(original)==list(r['original'])
    assert list(actual)==[(m,x,y) for x,y,m in r['notes']]
    m=actual[0][0]
    assert m==actual[-1][0] and m%12==s['degrees'][r['role']]
    t=round(s['t']*960)
    probe=t+round(s['d']*960)//5
    assert set(s['voicing'])=={k for x,y,k,h in notes if h==2 and x<=probe<y}
    frozen=lambda rows:[n for n in rows if n['tick']<t or n['track']!=2]
    assert frozen(prior)==frozen(current)
    shift=r['shift']
    offset=m-original[0][0]
    assert offset%12==0 and abs(shift)*4<=round(s['d']*960)
    for a,((k,x,y),(l,b,c)) in enumerate(zip(original,actual,strict=True)):
        assert k+offset==l
        if a:assert x+shift==b
        if a+1<len(actual):assert y+shift==c
    finger=[n['finger'] for n in current if n['track']==2 and (n['pitch'],n['tick'],n['end']) in actual]
    assert finger==r['fingers'] and all(abs(a-b)==1 for a,b in zip(finger,finger[1:]))
    assert len(current)-len(prior)==len(actual)-1
    assert s['event']+1<len(q['bass']) and i not in tr['omit']
    following=p['voicelines'][i+1],q['voicelines'][i+1]
    feedback=[k for k in ('next','choice20','rhythm_forecast','clock13') if following[0].get(k)!=following[1].get(k)]
    return dict(record,slot=i,role=r['role'],shift=shift,octaves=offset//12,delta=len(actual)-1,
        fingers_played=finger,previous=r['previous'],instrument=q['instrument'],rank=r['rank'],
        source_rank=r['source_rank'],future_ms=r['later_ms'],future_notes=r['retimed'],feedback=feedback,
        phrase=next(x['clause'] for x in tr['details']['approaches'] if x['slot']==i-1),
        tries=1+len(change['refusals']),reference=old['sha256'])

def main():
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(PLAYERS[1],)) as pool:
        for r in pool.map(run,tasks()):
            rows.append(r)
            if r['changed'] or len(rows)%32==0:
                print(len(rows),r['panel'],r['index'],r.get('delta'),r.get('feedback'),flush=True)
    path=WORK/'installed.json'
    path.write_text(json.dumps(rows,sort_keys=True)+'\n')
    changes=[r for r in rows if r['changed']]
    assert len(rows)==384
    summary=dict(requests=len(rows),changed=len(changes),unchanged=len(rows)-len(changes),
                 designs=len({(r['panel'],str(r['design'])) for r in changes}),
                 by_panel=Counter(r['panel'] for r in changes),by_role=Counter(r['role'] for r in changes),
                 quality=Counter(r['degree'] for r in changes),phase=Counter(r['phrase'] for r in changes),
                 lengths=Counter(r['delta']+1 for r in changes),attacks=sum(r['delta'] for r in changes),
                 shifted=sum(bool(r['shift']) for r in changes),different_register=sum(bool(r['octaves']) for r in changes),
                 fingers=sum(r['previous']!=r['fingers_played'][0] for r in changes),
                 next_feedback=Counter(k for r in changes for k in r['feedback']),
                 later=sum(bool(r['future_notes']) for r in changes))
    result=dict(archive=ARCHIVE,method=digest(Path(__file__)),rows=digest(path),summary=summary,changed=changes)
    (HERE/'replay.json').write_text(json.dumps(result,indent=1)+'\n')
    print(summary)
if __name__=='__main__':main()
