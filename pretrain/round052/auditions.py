"""Three fresh, ordinary requests, each played on both sealed workers."""
from pathlib import Path
import sys,os,json,subprocess
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def read(f):return json.loads(f.read_bytes())
def save(f,v):f.write_text(json.dumps(v,indent=1)+'\n')
def selections():
    cases=read(D/'transfer/panel.json')
    for label,j,i in [('opening',0,48),('inner',3,66),('minor',2,100)]:
        yield label,j,cases[i]['cfg']

def generate(player,folder,version):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r029 import join29
    tag=read(player/f'r{version}/manifest.json')['sha256']
    prefix='source' if version=='051' else 'return'
    items={}
    for label,j,cfg in selections():
        ident=prefix+'-r052-'+label
        p=reader.chains(**cfg)
        data=reader.verified51(p)
        dec=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        join29.judge(p,{},None,None)
        take=dict(reading(p),rounds=cfg['passes'])
        time=keyaudit.clock(dec[1])
        a,b=[round(t*960) for m,t,*_ in p['bass'][j:j+2]]
        attack=sorted((t,m) for t,u,m,h in dec[0] if h==2 and a<=t<b)
        assert len(attack)==3
        pattern=[[m,(time(t)-time(a))/960000] for t,m in attack]
        report=dict(id=p['seed'],seed=p['seed'],instrument=p['instrument'],sha256=sha256(data).hexdigest(),
             events=len(take['bass']),seconds=take['length'],contacts=len(rows),archive=tag,attacks=pattern)
        if version=='052':
            log=p['strokes24']
            assert log['automatic52'] and log['change']['event']==j
            report['reference']=log['reference']
        items[ident]=dict(report=report,config=cfg,take=take)
        (folder/(ident+'.mid')).write_bytes(data)
    save(folder/(version+'.json'),items)

def main(player):
    before=L.parent/'round051/player-1a7ca55fea43'
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    for path,ver in [(before,'051'),(player,'052')]:
        subprocess.run([sys.executable,'-IB',__file__,str(path),str(folder),ver],check=True)
    tag=read(player/'r052/manifest.json')['sha256']
    report=dict(checkpoint=tag,cases={},memoryPairs=[],changes={})
    source=dict(checkpoint=tag,takes={})
    for label,j,cfg in selections():
        ids=[]
        for ver,prefix in [('051','source'),('052','return')]:
            ident=prefix+'-r052-'+label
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
        before,after=(report['cases'][k]['attacks'] for k in ids)
        assert report['cases'][a]['sha256']==report['cases'][b]['reference']
        assert before[0]==after[0] and [k for k,t in before]==[k for k,t in after]
        shifts=[u[1]-v[1] for u,v in zip(after,before,strict=True)]
        assert max(map(abs,shifts))>=34.99
        print(label,[round(x,2) for x in shifts])
        report['changes'][b]=dict(event=j,start=start,end=end,before=before,after=after,shifts=shifts)
        report['memoryPairs'].append(dict(event=j,ids=ids,name=label))
    report['workerCount']=len(report['cases'])
    save(folder/'source.json',source)
    save(D/'takes.json',report)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:generate(path,Path(sys.argv[2]),sys.argv[3])
    else:main(path)
