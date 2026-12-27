"""All twenty-two improved ordinary readings under explicit cuts and transport."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round040.replay import read,WORK,PLAYERS,digest,init
from round036.continuity.check import one

def streams(task):
    label,i,cfg=task
    n=len(cfg['text'].replace('|',' ').split())
    opening,after=one(cfg,dict(keep=n),render=True)
    follow=None
    if after:
        follow,_=one(cfg,dict(after=after),render=True)
    full,_=one(cfg,{},render=False)
    return dict(panel=label,index=i,first=opening,finish=follow,full=full)

def main():
    tasks=[]
    for f in ('replay','transfer/results'):
        for row in read(HERE/(f+'.json'))['changed']:
            label=row.get('panel','round040')
            src=HERE.parent/label
            cases=(read(src/'frozen.json')['test'] if label=='round028' else read(src/'transfer/panel.json'))
            j=row['index']
            tasks.append((label,j,cases[j]['cfg']))
    assert len(tasks)==22
    report=dict(players={},script=digest(Path(__file__)))
    for player in PLAYERS:
        with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
            rows=list(pool.map(streams,tasks))
        data=json.dumps(rows,sort_keys=True).encode()
        path=WORK/('transport-'+player.name+'.json')
        path.write_bytes(data)
        report['players'][player.name]=dict(archive=digest(player.with_suffix('.zip')),evidence=digest(path))
        if player==PLAYERS[0]:baseline=data
        else:assert data==baseline
    summary={}
    for k in ('first','finish','full'):
        observed=[r[k] for r in rows if r[k] is not None]
        passed=[r for r in observed if 'contacts' in r]
        assert all(not v['earlier'] for v in passed)
        summary[k]=dict(attempted=len(observed),verified=len(passed),declined=len(observed)-len(passed),
                        contacts=sum(r['contacts'] for r in passed))
    report.update(summary=summary,cases=len(tasks),same=True)
    (HERE/'continuity.json').write_text(json.dumps(report,indent=1)+'\n')
    print(summary)
if __name__=='__main__':main()
