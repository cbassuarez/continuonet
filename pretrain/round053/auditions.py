"""Listen to preserving the first answer, then requesting a second and a last."""
from pathlib import Path
import sys,os,json,subprocess
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def read(f):return json.loads(f.read_bytes())
def save(f,v):f.write_text(json.dumps(v,indent=1)+'\n')
def cases():
    catalogue=read(D/'cadence/results.json')['records']
    for label,tonus,j,target in [('preserved','major',3,7),('return','minor',7,7),('ending','minor',11,11)]:
        cfg=catalogue['ground-ordered-'+tonus+'-after']['config']
        for arm in ['source','return']:
            old=arm=='source' and tonus=='major'
            kw=dict(cfg,answer=target) if arm=='return' or old else cfg
            yield label,j,arm+'-r053-'+label,kw,'052' if old else '053'
def generate(player,folder,version):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r029 import join29
    tag=read(player/f'r{version}/manifest.json')['sha256']
    items={}
    for label,j,ident,cfg,ver in cases():
        if ver!=version:continue
        p=reader.chains(**cfg)
        data=reader.verified52(p)
        dec=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        join29.judge(p,{},None,None)
        take=dict(reading(p),rounds=cfg['passes'])
        a,b=[round(t*960) for m,t,*_ in p['bass'][j:j+2]]
        upper=[(t,u,m) for t,u,m,h in dec[0] if h==2 and a<=t<b]
        report=dict(id=p['seed'],seed=p['seed'],instrument=p['instrument'],sha256=sha256(data).hexdigest(),
             events=len(take['bass']),seconds=take['length'],contacts=len(rows),archive=tag,attacks=upper,
             status=p['round024'].get('answer38',{}).get('status'))
        if ver=='053' and 'answer' in cfg:
            ordinary=reader.chains(**{k:v for k,v in cfg.items() if k!='answer'})
            ref=p['round024']['answer38']['reference']
            assert ref==ordinary['round024']['sha256']
            assert (data==reader.verified53(ordinary))==(label=='preserved')
            report['reference']=ref
        items[ident]=dict(report=report,config=cfg,take=take)
        (folder/(ident+'.mid')).write_bytes(data)
    save(folder/(version+'.json'),items)

def main(player):
    prior=L.parent/'round052/player-1b2a8b9c5ff3'
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    for path,ver in [(prior,'052'),(player,'053')]:
        subprocess.run([sys.executable,'-IB',__file__,str(path),str(folder),ver],check=True)
    tag=read(player/'r053/manifest.json')['sha256']
    report=dict(checkpoint=tag,cases={},memoryPairs=[],changes={},workerCount=6)
    source=dict(checkpoint=tag,takes={})
    for label,j,ident,cfg,ver in cases():
        row=read(folder/(ver+'.json'))[ident]
        report['cases'][ident]=row.pop('report')
        source['takes'][ident]=row
        if ident.startswith('source'):continue
        a,b='source-r053-'+label,ident
        old,new=(source['takes'][i]['take'] for i in (a,b))
        assert old['bass']==new['bass']
        start,end=old['bass'][j:j+2]
        assert [v for v in old['notes'] if v[1]<start]==[v for v in new['notes'] if v[1]<start]
        before,after=(report['cases'][k]['attacks'] for k in (a,b))
        assert len(after)==len(before)+2
        print(label,before,after)
        report['changes'][b]=dict(event=j,start=start,end=end,before=before,after=after)
        report['memoryPairs'].append(dict(event=j,ids=[a,b],name=label))
    save(folder/'source.json',source)
    save(D/'takes.json',report)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:generate(path,Path(sys.argv[2]),sys.argv[3])
    else:main(path)
