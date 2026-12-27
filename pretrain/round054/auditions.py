"""Controlled contrasts and ordinary, unprompted readings through one sealed reader."""
from pathlib import Path
from hashlib import sha256
import os,sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round024.takes import reading

def read(f):return json.loads(f.read_bytes())
def save(f,v):f.write_text(json.dumps(v,indent=1,allow_nan=False)+'\n')

SCORE=dict(text='C3*4 | A2*4 | F2*4 | D3*4 | G2*4',finish='C3*4',key='C',meter='4/4',
           instrument='harpsichord',timing='micro',school='continuo',seed=54101,bpm=74,passes=1)
def cases():
    for mode in ('plain','spread','neighbor','flourish','combined'):
        yield mode,5,dict(SCORE,ending=mode)
    for mode in ('repeat','neighbor'):
        yield 'link-'+mode,1,dict(SCORE,stroke=dict(event=0,mode='elide',bridge=mode))
        yield 'running-'+mode,1,dict(SCORE,stroke=dict(event=0,mode='wave',count=4,bridge=mode))
    for mode in ('wave','arc','circle','fan'):
        yield mode,1,dict(SCORE,stroke=dict(event=0,mode=mode,count=4))
    for seed,j in [(54105,1),(54109,1),(54111,5),(54115,5),(54120,5),(54125,1),(54419,1),(54349,5)]:
        yield 'auto-'+str(seed),j,dict(SCORE,seed=seed)

def tag(name):
    return ('source' if name=='plain' else 'return')+'-r054-'+name

def main(player):
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    assert sha256(player.with_suffix('.zip').read_bytes()).hexdigest()==read(D/'compression.json')['after_sha256']
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r029 import join29
    seal=read(player/'r054/manifest.json')['sha256']
    report=dict(checkpoint=seal,cases={},memoryPairs=[],workerCount=0)
    source=dict(checkpoint=seal,takes={})
    for name,j,cfg in cases():
        ident=tag(name)
        p=reader.chains(**cfg)
        data=reader.verified54(p)
        dec=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        join29.judge(p,{},None,None)
        perf=p['round024']['performance54']
        assert perf['status']==('plain' if name=='plain' else 'played'),(name,perf)
        assert perf['explicit']==(cfg['seed']==54101)
        assert reader.performance(p)['midi']==sha256(data).hexdigest()
        take=dict(reading(p),rounds=cfg['passes'])
        if name=='plain':
            plain=take
            control=sha256(data).hexdigest()
        elif perf['explicit']:
            assert perf['reference']==control,(control,perf)
            assert take['bass'][:2]==plain['bass'][:2]
            if 'ending' in cfg:
                assert perf['ending']['mode']==name and take['bass']==plain['bass']
                until=lambda t:[n for n in t['notes'] if n[1]<t['bass'][-1]]
                assert until(take)==until(plain)
            if 'running-' in name or 'link-' in name:
                event=perf.get('link') or perf['roll']['seam']
                assert event['kind']==cfg['stroke']['bridge']
                assert (event['bar']<event['off']<event['returned'])==(event['kind']=='neighbor')
            if 'roll' in perf:
                assert perf['roll']['span']>12000 and perf['roll']['attacks']==96
        else:
            assert not {'ending','stroke'}.intersection(cfg)
            ref=reader.chains(**cfg,ending='plain')
            assert perf['reference']==ref['round024']['sha256']!=sha256(data).hexdigest()
        report['cases'][ident]=dict(seed=p['seed'],instrument=p['instrument'],sha256=sha256(data).hexdigest(),
             events=len(take['bass']),seconds=take['length'],contacts=len(rows),archive=seal,
             performance=perf,at=take['bass'][j])
        report['memoryPairs'].append(dict(event=j,ids=[ident],name=name))
        source['takes'][ident]=dict(config=cfg,take=take)
        (folder/(ident+'.mid')).write_bytes(data)
        print(name,len(rows),perf.get('roll',{}).get('mode'),perf.get('link',{}).get('kind'),
              perf.get('ending',{}).get('mode'),flush=True)
    report['workerCount']=len(source['takes'])
    save(folder/'source.json',source)
    save(D/'takes.json',report)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
