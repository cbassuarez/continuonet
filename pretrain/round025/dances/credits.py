"""Validate source identity and license and retain no submitted user profile."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import catalog,write,members,OUT,SRC,SELECTED,ALTERNATES,EXCLUDE,usage


def audit():
    OUT.mkdir(parents=True,exist_ok=True)
    rows,seen=catalog()
    keys=set(SELECTED)|set(ALTERNATES)
    assert keys<=rows.keys()
    write(OUT/'catalog.json',rows)
    credits={}
    for k,payload in members(SRC/'metadata.tar.gz',{rows[k]['metadata'].lstrip('./'):k for k in keys}):
        d=json.loads(payload)
        score,meta=d['score'],d['data']
        r=rows[k]
        assert str(score['id'])==k and r['license_url']==meta['license_url']
        assert not meta.get('opened_dispute')
        assert r['license_conflict']=='False' and r['license'] in ('cc-zero','publicdomain')
        url='https://musescore.com/user/'+str(score['user']['id'])+'/scores/'+k
        credits[k]=dict(id=k,title=r['title'],license=r['license_url'],url=url,
                        groups=SELECTED[ALTERNATES.get(k,k)],conflict=False,
                        mxl=r['mxl'], best=r['is_best_path']=='True')
    excluded={}
    for k,r in rows.items():
        if k in keys:
            continue
        reason=EXCLUDE.get(k,'outside selected period, ambiguous attribution or arrangement')
        if r['license']=='publicdomain' and r['labels']==['S'] and k not in EXCLUDE:
            reason='geographic, generic dance, anonymous or unverified context'
        excluded[k]=reason
    print(seen,len(credits),len(excluded),usage(),flush=True)
    write(OUT/'credits.json',dict(credits=credits,excluded=excluded,counts=seen))


if __name__=='__main__':
    audit()
