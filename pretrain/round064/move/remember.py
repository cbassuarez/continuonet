"""Ablate older history only in an isolated verification process."""
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round064'
sys.path.insert(0,str(D))
from capture64 import earlier,pan
sys.path.insert(0,str(D.parents[1]))
from round024.takes import reading
def run():
    spec=earlier.init('064')
    import reader,keyaudit,substitution15,record
    from r064 import law64
    from r055 import guard55
    from r029 import join29
    from r044 import back44
    bank=json.loads((L/('takes-'+spec['source'])/'source.json').read_bytes())
    orig=json.loads((D.parent/'takes.json').read_bytes())
    assert bank['checkpoint']==orig['checkpoint']==spec['checkpoint']
    tests={}
    scores={}
    def keys(p):
        ns=[]
        clock=record.clock(p)[1]
        for v in p['voicelines']:
            f=v.get('flow54')
            if not f:continue
            for t,m in zip(f['times'],f['pitches'],strict=True):
                ns.append((clock(t/960),m,[x for a,x in f['extra62'] if a==t]))
        return ns
    for k,b in bank['takes'].items():
        cfg=b['config']
        assert all(x not in cfg for x in ('stroke','study','ending','pince'))
        p=reader.chains(**cfg)
        assert sha256(reader.verified64(p)).hexdigest()==orig['cases'][k]['sha256']
        full=keys(p)
        actual=law64.forecast
        with patch.object(law64,'forecast',lambda x:actual(x[-2:])):
            q=reader.chains(**cfg)
            raw=reader.verified64(q)
            ns,tempo,ppq=dec=keyaudit.decode(raw)
            hands=q['fingering']['assignments']
            assert substitution15.verify(*dec,hands)and keyaudit.scan(*dec)['passed']and ppq==960
            assert pan.keys(hands)==ns
            join29.complete(q,join29.sevenths(q,None),hands)
            assert all(back44.physical(q,m) for m in back44.motions(q))
            other=keys(q)
            take=dict(reading(q),rounds=cfg.get('passes',1))
            tests[k]=dict(take=take)
            diff=dict(midi=sha256(raw).hexdigest(),normal=orig['cases'][k]['sha256'],attacks=len(full),
                other=len(other),sameBass=p['bass']==q['bass'],sameRegistration=p['registration']==q['registration'],
                sameTiming=[x[0]for x in full]==[x[0]for x in other],
                samePartners=[x[2]for x in full]==[x[2]for x in other])
            assert diff['sameBass'] and diff['sameRegistration']
            if diff['sameTiming']:
                diff['changes']=[dict(index=j,at=a[0],short=b[1],full=a[1])
                   for j,(a,b)in enumerate(zip(full,other,strict=True))if a[1]!=b[1]]
            else:diff['changes']=None
            if k.endswith('circle'):
                assert diff['midi']==diff['normal']and not diff['changes']
            scores[k]=diff
        assert law64.forecast is actual
        print(k,diff['sameTiming'],diff['samePartners'],len(diff['changes']or []),flush=True)
    source=pan.encode(tests)
    (L/'two.json').write_bytes(source)
    out=dict(checkpoint=spec['checkpoint'],studyOnly=pan.sha(source),measures=scores)
    (D/'remember.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':run()
