"""Ask how many of the ordinary ending requests can already reach a terminal fifth."""
from pathlib import Path
import json,sys
from collections import Counter
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(PRE/'round076'))
import panel76 as test
def trial(c,mode):
    import reader,keyaudit,substitution15
    kw=dict(c,ending=mode)
    try:p=reader.chains(**kw)
    except ValueError as e:return dict(reason=str(e)[:128])
    r=reader.verified24(p);dec=keyaudit.decode(r)
    assert keyaudit.scan(*dec)['passed']and substitution15.verify(*dec,p['fingering']['assignments'])
    tr=p['round024'];e=tr.get('performance54',{})
    return dict(midi=test.pan.sha(r),last=p['structure'][-1]['voicing'],modes=e.get('ending'),status=e.get('status'),
                attempts=e.get('attempts'),finish=tr['details']['approaches'][-1]['faults'])
def main(ver,mode):
    seal=test.run.init(ver)
    out=D.parents[1]/'local/round077';out.mkdir(exist_ok=True,parents=True)
    rows=[];tally=Counter()
    for c,degree in test.sample('Cm'):
        if c['passes']!=1 or c['meter'] not in (4,3)or c['seed']%10>3:continue
        r=trial(c,mode)
        rows.append(dict(cfg=c,degree=degree,**r))
        tally[r.get('status')]+=1
        print(mode,c['seed'],degree,dict(tally),flush=True)
    data=dict(seal=seal['after_sha256'],mode=mode,rows=rows)
    (out/f'{ver}-pilot-{mode}.json').write_text(json.dumps(data,indent=1)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
