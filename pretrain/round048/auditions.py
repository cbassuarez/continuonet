"""Realized contrasts on one suspended grip, one fresh triad and two longer sweeps."""
import json,sys,os
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round048'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def load(p):return json.loads(p.read_bytes())

def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15
    from r029 import join29
    from r024.strokes import strokes24
    cases={v['id']:v['cfg'] for v in load(D/'contact/panel.json')}
    catalog=[('rise','r030-48-turn','held_up',3),('fall','r030-48-turn','held_down',3),
             ('crush','r030-2-arc','crush',1),('step','r030-2-arc','passing',1),
             ('hands','r030-2-arc','redistribute',1),('brush','r047-round039-17','alternate',11),
             ('organ','r030-37-neighbor','alternate',0)]
    checkpoint=load(player/'r048/manifest.json')['sha256']
    source=dict(checkpoint=checkpoint,takes={})
    report=dict(checkpoint=checkpoint,workerCount=2*len(catalog),cases={},memoryPairs=[],changes={})
    out=L/('takes-'+player.name)
    out.mkdir(exist_ok=True)
    for label,key,mode,event in catalog:
        ids=[]
        for arm,prefix in [('plain','source'),('stroke','return')]:
            name=prefix+'-r048-'+label
            cfg=dict(cases[key])
            if arm=='stroke':
                cfg.update(stroke=dict(mode=mode,event=event))
            p=reader.chains(**cfg)
            raw=reader.verified48(p)
            decoded=keyaudit.decode(raw)
            rows=p['fingering']['assignments']
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,rows)
            join29.complete(p,join29.sevenths(p,None),rows)
            take=dict(reading(p),rounds=cfg.get('passes',1))
            if arm=='stroke':
                log=p['strokes24']
                assert log['status']=='explicit' and log['reference']==report['cases'][ids[0]]['sha256'],log
                assert raw==strokes24.verify(p)
                assert log['change']['event']==event and take['bass']==plain['bass']
                a,u=take['bass'][event:event+2]
                def fixed(v):return [n for n in v['notes'] if not a<=n[1]<u]
                assert fixed(take)==fixed(plain)
                report['changes'][name]=dict(mode=mode,event=event,start=a,end=u,**log['change']['observed'])
            else:plain=take
            report['cases'][name]=dict(id=key,arm=arm,sha256=sha256(raw).hexdigest(),contacts=len(rows),
                      events=len(take['bass']),seed=cfg['seed'],instrument=p['instrument'],seconds=take['length'])
            ids.append(name)
            source['takes'][name]=dict(config=cfg,take=take)
            (out/(name+'.mid')).write_bytes(raw)
        report['memoryPairs'].append(dict(event=event,ids=ids,name=label))
        print(label,key,a,u,[m['pitch'] for m in log['change']['observed']['attacks']],flush=True)
    (out/'source.json').write_text(json.dumps(source)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
