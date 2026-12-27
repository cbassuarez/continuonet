"""The only two different ordinary pairs in the grid test. Use the existing player controls."""
import json,sys,os
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round050'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def read(p):return json.loads(p.read_bytes())

def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15
    from r029 import join29
    checkpoint=read(player/'r050/manifest.json')['sha256']
    source=dict(checkpoint=checkpoint,takes={})
    report=dict(checkpoint=checkpoint,workerCount=4,cases={},memoryPairs=[],changes={})
    out=L/('takes-'+player.name)
    out.mkdir(exist_ok=True)
    for seed,label,event in [(50117,'start',0),(50115,'third',2)]:
        sample=read(L/'contrast'/f'1-6-{seed}.json')
        ids=[]
        for style,prefix,arm in [('gigue','source','b'),('sicilienne','return','a')]:
            name=prefix+'-r050-'+label
            cfg=dict(sample['cfg'],style=style)
            p=reader.chains(**cfg)
            raw=reader.verified50(p)
            decoded=keyaudit.decode(raw)
            rows=p['fingering']['assignments']
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,rows)
            assert p['mr06']['style']==p['round024']['style']==style
            assert sample[arm]['sha']==sha256(raw).hexdigest()
            join29.judge(p,{},None,None)
            take=dict(reading(p),rounds=1)
            a,u=take['bass'][event:event+2]
            if arm=='a':
                assert plain['bass'][:event+2]==take['bass'][:event+2]
                assert [n for n in plain['notes'] if n[1]<a]==[n for n in take['notes'] if n[1]<a]
                def heard(v):return [n[0] for n in v['notes'] if a<=n[1]<u]
                assert heard(take)!=heard(plain)
                report['changes'][name]=dict(event=event,start=a,end=u,gigue=heard(plain),
                       sicilienne=heard(take),later_clock_difference_ms=max(abs(x-y)*1000
                          for x,y in zip(plain['bass'],take['bass'],strict=True)))
                print(label,report['changes'][name])
            else:plain=take
            report['cases'][name]=dict(id=seed,arm=style,sha256=sha256(raw).hexdigest(),contacts=len(rows),
                      events=len(take['bass']),seed=seed,instrument=p['instrument'],seconds=take['length'])
            ids.append(name)
            source['takes'][name]=dict(config=cfg,take=take)
            (out/(name+'.mid')).write_bytes(raw)
        report['memoryPairs'].append(dict(event=event,ids=ids,name=label))
    (out/'source.json').write_text(json.dumps(source)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
