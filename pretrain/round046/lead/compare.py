"""Verify the exposed R044 private replay and summarize its paired differences."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def load(tag):return json.loads((HERE/(tag+'.json')).read_bytes())['rows']
def total(rows,key):return sum(len(v[key]) if type(v[key])==list else v[key] for v in rows.values())


def main():
    first,last=load('original'),load('staged')
    assert len(first)==17 and first.keys()==last.keys()
    unkept={n for n,x in first.items() if x['errors']}
    gaps={n for n,x in first.items() if x['failed']}
    assert unkept=={'120','124'} and gaps=={'10','14','41','44','47','77'}
    assert gaps|unkept=={n for n,x in last.items() if x['extended']}
    for n,x in last.items():
        old=first[n]
        assert x['marks']==old['marks'] and x['off_seam']==old['off_seam']
        assert x['joins']==old['joins'] and not x['failed'] and not x['errors']
        if not x['extended']:
            assert all(v==x[k] for k,v in old.items())
            continue
        assert (x['clock']==old['clock'])==(x['bass']==old['bass'])==(n!='120')
        assert x['pinned']==(n!='120')
        assert (x['omit']==old['omit'])==(n!='41')
        if n in unkept:
            assert x['binds']==[b for b in old['binds'] if b[0]!=12]
            assert x['bind_rejections']>0
        print(n,x['joins'],len(x['marks']),len(x['binds']),x['pinned'],old['count'],x['count'])
    for k in ('joins','failed','marks','off_seam','binds','errors','count'):
        print(k,total(first,k),total(last,k))


if __name__=='__main__':main()
