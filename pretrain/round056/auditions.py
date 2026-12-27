"""Two matched whole readings plus the same unforced player with its natural clock."""
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
from pairs import driver,read,save,L
from round024.takes import reading
def main():
    info=read(D/'candidate.json')
    p=L/info['source']
    assert driver.fixed33.pins(p,True)['archive']==info['after_sha256']
    panel=driver.panel()
    choice=read(D/'pairs.json')['selected']
    assert choice is not None
    driver.fixed33.init(p)
    import reader,keyaudit,substitution15
    from r029 import join29
    report=dict(checkpoint=info['checkpoint'],cases={},matched=[],memoryPairs=[],workerCount=0)
    folder=L/('takes-'+p.name)
    folder.mkdir(exist_ok=True)
    bank=dict(checkpoint=info['checkpoint'],takes={})
    for sig,label in (('3/4','three'),('6/8','two')):
        job=[r for r in panel if r['whole']['meter']==sig][choice]
        cfg=job['whole']
        ref=[r for r in read(L/'pairs-candidate.json') if r['meter']==sig][choice]
        assert cfg==ref['score']
        for fixed in (True,False):
            ident='return-r056-'+('fixed-' if fixed else 'live-')+label
            with driver.fixed33.fixed(2*job['width']+1) if fixed else nullcontext():
                r=reader.chains(**cfg)
            raw=reader.verified56(r)
            notes,tempo,ppq=dec=keyaudit.decode(raw)
            rows=r['fingering']['assignments']
            assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
            assert sha256(raw).hexdigest()==reader.performance(r)['midi']
            join29.judge(r,{},None,None)
            if fixed:
                assert list(map(list,notes))==ref['notes'] and list(map(list,tempo))==ref['clock']
            else:report['workerCount']+=1
            take=dict(reading(r),rounds=cfg['passes'])
            report['cases'][ident]=dict(seed=r['seed'],instrument=r['instrument'],sha256=sha256(raw).hexdigest(),
                events=len(r['bass']),seconds=take['length'],contacts=len(rows),archive=info['checkpoint'],
                fixed=fixed,at=take['bass'][1])
            report['memoryPairs'].append(dict(event=1,ids=[ident],name=ident))
            bank['takes'][ident]=dict(config=cfg,take=take)
            (folder/(ident+'.mid')).write_bytes(raw)
            print(ident,tempo[:2],len(notes))
    a,b=[bank['takes']['return-r056-fixed-'+n]['take'] for n in ('three','two')]
    assert a['bass']==b['bass'] and a['notes']!=b['notes']
    save(folder/'source.json',bank)
    save(D/'takes.json',report)
if __name__=='__main__':main()
