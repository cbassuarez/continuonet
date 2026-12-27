"""Copy the sealed player's ordinary plans, never changing its returned decisions."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import gzip,os,pickle,json,sys,traceback
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parents[1]/'round039'/'guard'))
import capture as c
t=c.t
OLD=ROOT/'local/round039'
OUT=ROOT/'local/round040/intent'
PANELS=('round028','round035','round038','round039')
PIN_REPLAY='410cbc9d0c9ff7336ebeed4b0ae6152dfd3031294304a0bbf83c420bd981252d'
PIN_XFER='711b509027f21843bed7e234f6cdb440b108e777c2333571bef38bfa00a22034'


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    base=HERE.parents[1]
    replay=t.pinned(base/'round039/replay.json',PIN_REPLAY)
    transfer=t.pinned(base/'round039/transfer/results.json',PIN_XFER)
    player=c.PLAYER.name
    refs=t.pinned(OLD/f'replay-{player}.json',replay['pins'][player])['rows']
    final=t.pinned(OLD/f'transfer/{player}.json',transfer['pins']['round039/'+player]['results'])['results']
    paths=dict(replay['panel'])
    paths['round039/transfer/panel.json']=transfer['pins']['panel']
    assert tuple(k[:8] for k in paths)==PANELS
    for path,sha in paths.items():
        panel=path[:8]
        rows=t.pinned(base/path,sha)
        if panel=='round028':rows=rows['test']
        assert len(rows)==96
        for i,row in enumerate(rows):
            if panel=='round039':
                expected=final[i]
                assert expected['index']==i and expected['status']=='played'
            else:
                expected=refs[PANELS.index(panel)*96+i]
                assert (expected['panel'],expected['index'])==(panel,i)
            yield panel,i,row,expected['midi'],expected['fingers']


def filename(panel,i):
    return OUT/f'{panel}-{i:02d}.pkl.gz'


def check(data,p,midi,fingers):
    import reader,keyaudit,assess10,substitution15
    from r024.ledger24 import fingerprint
    panel=data['panel']
    source=data['source']
    tr=p['round024']
    assert p['seed']==data['cfg']['seed']==source['seed']
    assert tr['model']=='R039'
    assert assess10.encode(source)==data['source_midi']
    assert reader.verified39(p)==data['final_midi']
    old,new=map(t.sha,(data['source_midi'],data['final_midi']))
    assert new==midi and old==source['round022']['sha256']==tr['ground28']['source']
    assignments=p['fingering']['assignments']
    assert (t.sha(t.encoded(assignments)) if panel=='round039' else fingerprint(assignments))==fingers
    for piece,raw in ((source,data['source_midi']),(p,data['final_midi'])):
        notes,tempo,ppq=keyaudit.decode(raw)
        assert ppq==960 and substitution15.verify(notes,tempo,ppq,piece['fingering']['assignments'])
        assert notes==sorted((round(a['on']*960),round(a['end']*960),a['m'],
                             0 if a['bass'] else 2 if a['hand']=='R' else 1) for a in piece['actions'])
    return old,new


def measure(job):
    import reader,assess10
    from r028 import ground28
    panel,i,row,midi,fingers=job
    dest=filename(panel,i)
    called=[]
    plan=ground28.plan
    def observe(base,packet,respond):
        called.append((deepcopy(base),deepcopy(packet)))
        return plan(base,packet,respond)
    with patch.object(ground28,'plan',observe):
        p=reader.chains(**row['cfg'])
    assert ground28.plan is plan and len(called)==1
    source,packet=called[0]
    data=dict(panel=panel,index=i,cfg=row['cfg'],design=row['design'],degree=row['degree'],
              source=source,packet=packet,final=p,source_midi=assess10.encode(source),final_midi=reader.verified39(p))
    old,new=check(data,p,midi,fingers)
    raw=gzip.compress(pickle.dumps(data,protocol=5),compresslevel=3,mtime=0)
    with dest.with_suffix('.part').open('wb') as f:
        f.write(raw)
    dest.with_suffix('.part').replace(dest)
    return dict(panel=panel,index=i,source=old,final=new,selected=p['round024']['ground28']['selected'],
                path=dest.name,size=len(raw),digest=t.sha(raw))


def trial(job):
    try:
        return measure(job)
    except Exception:
        return dict(panel=job[0],index=job[1],error=traceback.format_exc())


def main():
    tasks=list(jobs())
    assert len(tasks)==384
    OUT.mkdir(parents=True,exist_ok=True)
    results=[]
    with ProcessPoolExecutor(max_workers=3,initializer=c.enter) as pool:
        for r in pool.map(trial,tasks,chunksize=1):
            if 'error' in r and not any('error' in z for z in results):print(r,flush=True)
            results.append(r)
            if len(results)%12==0:
                print('done',len(results),'errors',sum('error' in z for z in results),flush=True)
    (OUT/'index.json').write_bytes(t.encoded(dict(method=t.sha(Path(__file__).read_bytes()),results=results)))
    assert not any('error' in z for z in results)


if __name__=='__main__':
    main()
