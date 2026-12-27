"""Same request and draw on each archived player. Check all activity controls."""
from pathlib import Path
import sys,os,json,subprocess
from hashlib import sha256
from unittest.mock import patch
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent)]
from panel import cases
from round024.takes import reading
def read(f):return json.loads(f.read_bytes())
def save(f,x):f.write_text(json.dumps(x,indent=1)+'\n')
def selections():
    yield 'six',9,dict(text='C3 A2 D3 | E3:6 F3 G2',meter='3/4',seed=50102,bpm=80,passes=2,
                        finish='C3*3',instrument='harpsichord',timing='micro',key='C',florid=1,school='continuo')
    kept=set()
    played=sorted((r for r in read(D/'results.json')['rows'] if r.get('status')=='accepted'),
               key=lambda r:(r['after']==r['cue-muted']['played'],r['after']==r['prior-muted']['played'],
                             r['after']==r['recent']['played'],-abs(len(r['after'])-len(r['before'])),r['job']))
    for r in played:
        if r['n'] in kept:continue
        kept.add(r['n'])
        yield 'line'+str(r['n']),r['event'],list(cases())[r['job']][1]
        if len(kept)==3:return

def generate(player,folder,version):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r042 import memory42 as mem
    from r029 import join29
    tag=read(player/f'r{version}/manifest.json')['sha256']
    prefix='source' if version=='050' else 'return'
    items={}
    for label,j,cfg in selections():
        ident=prefix+'-r051-'+label
        p=reader.chains(**cfg)
        data=reader.verified50(p)
        dec=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        join29.judge(p,{},None,None)
        take=dict(reading(p),rounds=cfg['passes'])
        report=dict(id=p['seed'],seed=p['seed'],instrument=p['instrument'],sha256=sha256(data).hexdigest(),
             events=len(take['bass']),seconds=take['length'],contacts=len(rows),archive=tag)
        if version=='051':
            log=p['round024']['memory42']
            assert log['event']==j and log['status']=='accepted'
            assert mem.witness(p,dec,j)[1]==log['after']
            report.update(memory=log,controls={})
            for mode in ('recent','timing','prior-muted','cue-muted'):
                with patch.object(mem,'correction',lambda xs,k:mem.net.score(xs,k,mode)):
                    q=reader.chains(**cfg)
                    out=reader.verified51(q)
                    report['controls'][mode]=mem.witness(q,keyaudit.decode(out),j)[1]
        items[ident]=dict(report=report,config=cfg,take=take)
        (folder/(ident+'.mid')).write_bytes(data)
    save(folder/(version+'.json'),items)

def main(player):
    before=L.parent/'round050/player-6e58f7de94af'
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    for path,ver in [(before,'050'),(player,'051')]:
        subprocess.run([sys.executable,'-IB',__file__,str(path),str(folder),ver],check=True)
    tag=read(player/'r051/manifest.json')['sha256']
    report=dict(checkpoint=tag,cases={},memoryPairs=[],changes={})
    source=dict(checkpoint=tag,takes={})
    for label,j,cfg in selections():
        ids=[]
        for ver,prefix in [('050','source'),('051','return')]:
            ident=prefix+'-r051-'+label
            row=read(folder/(ver+'.json'))[ident]
            report['cases'][ident]=row.pop('report')
            source['takes'][ident]=row
            assert row['config']==cfg
            ids.append(ident)
        a,b=ids
        old,new=(source['takes'][i]['take'] for i in ids)
        assert old['bass']==new['bass']
        start,end=old['bass'][j:j+2]
        assert [v for v in old['notes'] if v[1]<start]==[v for v in new['notes'] if v[1]<start]
        change=report['cases'][b]['memory']
        assert change['reference']==report['cases'][a]['sha256']
        assert change['before']!=change['after']
        print(label,change['before'],change['after'],report['cases'][b]['controls'])
        report['changes'][b]=dict(event=j,start=start,end=end,before=change['before'],after=change['after'])
        report['memoryPairs'].append(dict(event=j,ids=ids,name=label))
    report['workerCount']=len(report['cases'])
    save(folder/'source.json',source)
    save(D/'takes.json',report)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:generate(path,Path(sys.argv[2]),sys.argv[3])
    else:main(path)
