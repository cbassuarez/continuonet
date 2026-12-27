"""Compare even and performed spreads with the same first key, fingers and note-offs."""
from pathlib import Path
from hashlib import sha256
import json,sys,os
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round049'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def load(p):return json.loads(p.read_bytes())

def main(player):
    cases=load(D.parent/'round030/cues/frozen.json')['cases']
    sweep={row['id']:row for row in load(D/'sweep.json')['rows']}
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15
    from r029 import join29
    from r024.strokes import strokes24
    catalog=[('arc',2,'plain'),('late',2,'even'),('middle',8,'even'),('early',18,'even'),
             ('broad',36,'even'),('brief',78,'plain')]
    checkpoint=load(player/'r049/manifest.json')['sha256']
    source=dict(checkpoint=checkpoint,takes={})
    report=dict(checkpoint=checkpoint,workerCount=2*len(catalog),cases={},memoryPairs=[],changes={})
    out=L/('takes-'+player.name)
    out.mkdir(exist_ok=True)
    for label,key,base in catalog:
        row=sweep[key]
        event=row['rise']['event']
        ids=[]
        for arm,prefix in [(base,'source'),('rise','return')]:
            name=prefix+'-r049-'+label
            cfg=dict(cases[key]['cfg'])
            if arm!='plain':
                cfg.update(stroke=dict(mode=arm,event=event))
            p=reader.chains(**cfg)
            raw=reader.verified49(p)
            decoded=keyaudit.decode(raw)
            rows=p['fingering']['assignments']
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,rows)
            join29.complete(p,join29.sevenths(p,None),rows)
            take=dict(reading(p),rounds=cfg['passes'])
            if arm!='plain':
                log=p['strokes24']
                assert log['status']=='explicit' and log['reference']==row['source']
                assert raw==strokes24.verify(p) and row[arm]['sha256']==log['sha256']
                assert log['change']['event']==event
            else:
                assert sha256(raw).hexdigest()==row['source']
            a,u=take['bass'][event:event+2]
            grip=[n for n in take['notes'] if a<=n[1]<u]
            assert len(grip)==4
            if arm=='rise':
                assert take['bass']==plain['bass']
                def fixed(v):return [n for n in v['notes'] if not a<=n[1]<u]
                assert fixed(take)==fixed(plain)
                ordered=lambda g:sorted(g,key=lambda x:x[0])
                first,second=ordered(original),ordered(grip)
                assert [r[:1]+r[2:] for r in first]==[r[:1]+r[2:] for r in second]
                assert first[:2]==second[:2]
                shifts=[round(1000*(y[1]-x[1]),3) for x,y in zip(first,second)]
                assert max(map(abs,shifts))>=15
                report['changes'][name]=dict(mode=arm,event=event,start=a,end=u,
                            control=base,relative=shifts,**log['change']['observed'])
            else:plain,original=take,grip
            report['cases'][name]=dict(id=key,arm=arm,sha256=sha256(raw).hexdigest(),contacts=len(rows),
                      events=len(take['bass']),seed=cfg['seed'],instrument=p['instrument'],seconds=take['length'])
            ids.append(name)
            source['takes'][name]=dict(config=cfg,take=take)
            (out/(name+'.mid')).write_bytes(raw)
        report['memoryPairs'].append(dict(event=event,ids=ids,name=label))
        print(label,key,a,u,shifts,flush=True)
    (out/'source.json').write_text(json.dumps(source)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
