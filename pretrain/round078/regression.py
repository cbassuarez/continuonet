"""Compare every inherited regression request against its verified R075 reading."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,traceback
version=sys.argv[1] if len(sys.argv)>1 else '078'
assert version.isdigit() and len(version)==3
D=Path(__file__).resolve().parent.parent/('round'+version)
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round054.regression import capture as audit
def main():
    seal=audit.read(D/'candidate.json')
    player=L/seal['source']
    baseline=(L.parent/'round075/regression.jsonl').read_bytes()
    old=list(map(json.loads,baseline.splitlines()))
    frozen=audit.read(D.parent/'round075/regression.json')['jobs']
    panel=list(audit.requests())
    assert len(panel)==len(old)==len(frozen)==400
    audit.check(player,version,seal['after_sha256'])
    import reader,keyaudit,mr09,substitution15
    from r029 import join29
    from r044 import back44
    assert getattr(reader,'round'+version) is reader.chains
    for m in (reader,keyaudit,mr09,substitution15,join29,back44):setattr(audit,m.__name__.split('.')[-1],m)
    audit.arm,audit.version='normal',version
    rows=[]
    with (L/'regression.jsonl').open('wb') as log:
        for j,(args,o,prior) in enumerate(zip(panel,old,frozen,strict=True)):
            group,i,cfg,degree,match=args
            assert o['midi']==prior['midi'] and prior['case']==group+'-'+str(i)
            try:
                a=json.loads(audit.jsonbytes(audit.save(*args)))
                log.write(audit.jsonbytes(a)+b'\n')
                errors=a['bad']
                if a['bass']!=o['bass']:errors.append('score')
                if not set(a['holds'])>=set(o['holds']):errors.append('hold')
                if not all(r in a['marks'] for r in o['marks']):errors.append('direction')
                same=all(a[k]==o[k] for k in ('midi','tempo','hands','acts','written'))
                row=dict(case=prior['case'],meter=cfg.get('meter'),midi=a['midi'],same=same,bad=errors,
                         difference=[k for k in ('midi','tempo','hands','acts','written') if a[k]!=o[k]],holds=len(a['holds']),marks=len(a['marks']))
            except Exception:
                row=dict(case=prior['case'],bad=[traceback.format_exc()],same=False)
                log.write(audit.jsonbytes(row)+b'\n')
            rows.append(row)
            if j%50==0 or row['bad']:print(j,row,flush=True)
    summary=dict(calls=len(rows),identical=sum(r['same'] for r in rows),bad=sum(bool(r['bad']) for r in rows),
                 holds=sum(r.get('holds',0) for r in rows),marks=sum(r.get('marks',0) for r in rows),
                 meters=Counter(str(r.get('meter')) for r in rows))
    print(summary)
    result=dict(archive=seal['after_sha256'],summary=summary,prior=sha256(baseline).hexdigest(),jobs=rows)
    (D/'regression.json').write_text(json.dumps(result,indent=1)+'\n')
    assert summary['bad']==0
if __name__=='__main__':main()
