"""Compare open hands, follow-on statements and full transported readings with R041."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round041.comparison import init,PLAYERS as prev,WORK as priorwork,digest,read
WORK=priorwork.parent/'round042'
PLAYERS=[prev[-1],WORK/'player-9dbbd899f0ff']
from round040.continuity import streams

def main():
    source=HERE.parent/'round041/continuity.json'
    before=read(source)
    old=priorwork/('transport-'+PLAYERS[0].name+'.json')
    pin={k:before[k] for k in ('archive','evidence')}
    assert pin==dict(archive=digest(PLAYERS[0].with_suffix('.zip')),evidence=digest(old))
    jobs=[]
    for row in read(old):
        name,i=row['panel'],row['index']
        src=HERE.parent/name
        panel=read(src/'frozen.json')['test'] if name=='round028' else read(src/'transfer/panel.json')
        jobs.append((name,i,panel[i]['cfg']))
    assert len(jobs)==22
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(PLAYERS[1],)) as pool:
        rows=list(pool.map(streams,jobs))
    path=WORK/('transport-'+PLAYERS[1].name+'.json')
    path.write_text(json.dumps(rows,sort_keys=True))
    assert digest(path)==digest(old)
    test=dict(script=digest(Path(__file__)),reference=digest(source),same=True,cases=len(rows),
        summary=before['summary'],archive=digest(PLAYERS[1].with_suffix('.zip')),evidence=digest(path))
    (HERE/'continuity.json').write_text(json.dumps(test,indent=1)+'\n')
    print(test['summary'])
if __name__=='__main__':main()
