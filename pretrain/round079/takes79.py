"""Ordinary air and chaconne examples, no override of the shared player's choices."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path[:0]=[str(PRE/'round077'),str(PRE/'round071/hand'),str(PRE)]
from terminal77 import inputs,run,pan
from transfer71 import cases
def reading(p):
    import record,acoustics11
    sec=record.clock(p)[1]
    return dict(bass=[sec(t)for m,t,*_ in p['bass']],length=sec(p['length']),
        notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
               for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)])
L=PRE.parent/'local'/D.name
def scores():
    groups={'independent':{772074:'sixth',772056:'inner',772112:'rise',772000:'organ',772005:'organ-long'},
            'original':{761052:'spread',761055:'neighbor',761253:'earlier'}}
    for arm,d in groups.items():
        for f,c,k in inputs(arm):
            if c['seed'] not in d:continue
            label=d[c['seed']]
            if arm=='original'and c['key']!=('Dm'if label=='earlier'else'Cm'):continue
            yield label+('-major' if k=='V' else '-minor'),k,dict(c,style='air',florid=1,closing='key')
    yield 'lone-sharp',None,dict(cases('key'))['748258']
def save(p,data):
    p.write_text(json.dumps(data,indent=1,allow_nan=False,default=lambda x:x.item())+'\n')
def generate(v):
    spec=run.init(v)
    import reader,keyaudit,mr09,substitution15
    assert reader.chains is getattr(reader,'round'+v)
    out=L/('takes-'+spec['source']);out.mkdir(exist_ok=True)
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for name,degree,cfg in scores():
        assert not {'study','ending','stroke','remember','upper','pince','projection','repeat'}&cfg.keys()
        tag='source-r079-'+name
        p=reader.chains(**cfg);raw=reader.verified24(p)
        dec=keyaudit.decode(raw)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        assert mr09.verify(p,dec)==p['mr09']['joined']
        assert dec[0]==pan.keys(rows)
        data=reader.performance(p)
        assert data['midi']==sha256(raw).hexdigest()
        take=reading(p);take['rounds']=1
        tr=p['round024'];e=tr.get('performance54',{}).get('ending')
        last=p['structure'][-1]
        cut=round(last['t']*960)
        if degree:
            assert last['b']%12=={'Em':11,'Cm':7,'Dm':9}[cfg['key']]
            assert (last['degrees'][3]-last['b'])%12==(4 if degree=='V'else 3)
            assert any(x==cut and m==last['b'] and h==0 for x,y,m,h in dec[0])
            if v=='079':
                assert not any(a['faults'] for a in tr['details']['approaches'])
        elif v=='079':
            assert data['midi']==json.loads((PRE/'round078/diagnostic.json').read_bytes())['full']['midi']
        record=dict(ordinary=True,degree=degree,seed=cfg['seed'],sha256=data['midi'],
           events=len(take['bass']),contacts=len(take['notes']),instrument=cfg['instrument'],at=take['bass'][-1],
           seconds=take['length'],label=name,ending=e,grip=last['voicing'],mode=(e or{}).get('mode','plain'),
           previous=pan.fp([n for n in rows if n['track']!=2 or n['tick']<cut]),
           lower=pan.fp([n for n in rows if n['track']!=2]),clock=pan.fp(dec[1]),
           preparation=tr.get('arrival24',{}).get('preparation77'),
           attacks=sorted([m,a-cut,b-cut]for a,b,m,h in dec[0]if a>=cut and h==2))
        print(name,record['mode'],record['contacts'],data['midi'][:9],flush=True)
        (out/(tag+'.mid')).write_bytes(raw)
        report['cases'][tag]=record
        bank['takes'][tag]=dict(config=cfg,take=take)
    assert len(bank['takes'])==17
    save(out/'source.json',bank)
    save(D/('before.json' if v=='075'else 'takes.json'),report)
if __name__=='__main__':generate(sys.argv[1])
