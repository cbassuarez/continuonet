"""Retain the two signal contrasts plus one formerly refused and one high-residual reading."""
import json,sys,os
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round047'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def load(p):return json.loads(p.read_bytes())

def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15
    from r029 import join29
    from r031 import commit31
    cases={v['id']:v for g in ('pairs','planned') for v in load(L/'contact'/(g+'.json'))}
    signals=load(D/'acoustic/signals.json')
    keys=[v['id'] for v in signals['windows']]
    keys+=[load(L/'contact/planned.json')[0]['id'],
           max((r for r in signals['rows'] if r['group']=='planned'),key=lambda x:x['attack']['vsNext'])['id']]
    checkpoint=load(player/'r047/manifest.json')['sha256']
    source=dict(checkpoint=checkpoint,takes={})
    report=dict(checkpoint=checkpoint,workerCount=2*len(keys),cases={},memoryPairs=[],changes={})
    out=L/('takes-'+player.name)
    out.mkdir(exist_ok=True)
    for key,label in zip(keys,['sustain','approach','recovered','short'],strict=True):
        pair=cases[key]
        event=pair['event']
        ids=[]
        for arm,prefix in [('plain','source'),('turn','return')]:
            name=prefix+'-r047-'+label
            cfg=pair[arm]['config']
            p=reader.chains(**cfg)
            raw=reader.verified47(p)
            decoded=keyaudit.decode(raw)
            rows=p['fingering']['assignments']
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,rows)
            join29.complete(p,join29.sevenths(p,None),rows)
            take=dict(reading(p),rounds=cfg['passes'])
            assert take==pair[arm]['take']
            if arm=='turn':
                log=p['round024']['pince']
                assert log['status']=='explicit' and log['reference']==report['cases'][ids[0]]['sha256']
                commit31.check(log,rows)
            report['cases'][name]=dict(id=key,arm=arm,sha256=sha256(raw).hexdigest(),contacts=len(rows),
                      events=len(take['bass']),seed=cfg['seed'],instrument=p['instrument'],seconds=take['length'])
            ids.append(name)
            source['takes'][name]=pair[arm]
            (out/(name+'.mid')).write_bytes(raw)
        notes=[take['notes'][j] for j in pair['turn_left']]
        report['memoryPairs'].append(dict(event=event,ids=ids,name=label))
        report['changes'][ids[-1]]=dict(event=event,notes=notes,next=take['notes'][pair['next'][1]],fingers=log['fingers'])
        print(label,key,[m for m,a,b,r in notes],take['bass'][event],flush=True)
    (out/'source.json').write_text(json.dumps(source)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
