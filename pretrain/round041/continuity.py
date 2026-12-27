"""Compare open hands, follow-on statements and full transported readings with R040."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round041.comparison import init,PLAYERS,WORK,prior,digest,read
from round040.continuity import streams

def main():
    source=prior.HERE/'continuity.json'
    before=read(source)
    old=prior.WORK/('transport-'+PLAYERS[0].name+'.json')
    pin=before['players'][PLAYERS[0].name]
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
