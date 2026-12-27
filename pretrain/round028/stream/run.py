"""Run every frozen pair and both known failure controls using the sealed R028 player."""
from pathlib import Path
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from material import PANEL,LOCK,pair,handoff
from search import run,preserved


def summarize(rows):
    played=[r for r in rows if r['status']!='declined']
    joined=[r for r in played if 'offers' in r]
    def total(method,cap):
        return sum(r['offers'].get(method,{}).get('ms',81)<=cap for r in joined)
    return dict(requests=len(rows),played=len(played),eligible=len(joined),
        zero_keys=sum(r['zero']['keys'] for r in played),zero_fingers=sum(r['zero']['assigned'] for r in played),
        zero_faults=Counter(k for r in played for k in r['zero']['pressure']),
        outcomes=Counter(r['status'] for r in rows),rejections=Counter(v for r in joined for v in r['rejections']),
        segment_rejections=Counter(v for r in played for k in ('first','second') for v in r[k]['failures']),
        clipped=sum(bool(r['first']['clipped']) for r in played),dropped=sum(len(r['first']['near_drop']) for r in played),
        transfers=sum(r[k]['transfers'] for r in played for k in ('first','second')),
        transfer_pairs=sum(any(r[k]['transfers'] for k in ('first','second')) for r in played),
        reported_faults=sum(any(v['faults'] for k in ('first','second') for v in r[k]['approaches']) for r in played),
        unresolved=sum(r[k]['unresolved'] for r in played for k in ('first','second')),
        missing=sum(r[k]['missing'] for r in played for k in ('first','second')),
        at_most={cap:{m:total(m,cap) for m in ('fixed','right','both')} for cap in (0,20,40,60,80)})


def controls():
    results={}
    for name,v in handoff.live['scores'].items():
        cfg=[]
        for win in v['winners']:
            c=dict(win['config'])
            del c['tries'],c['silent']
            cfg.append(c)
        parts,evidence=pair(dict(name=name,first=cfg[0],second=cfg[1]))
        assert [evidence[k]['source'] for k in ('first','second')]==[n['sha256'] for n in v['winners']]
        item=run(parts,evidence)
        raw,_,start=handoff.joined(*parts,0)
        length=len(parts[0]['rows'])
        altered=raw[:]
        altered[0]=dict(raw[0],finger=raw[0]['finger']%5+1)
        assert not preserved(raw,altered,length,'both')
        if name=='major':
            assert item['zero']['bound_ms']==94 and 'fixed' not in item['offers']
        else:
            assert item['status']=='segment rejection' and 'transfer window' in item['first']['failures']
            i=next(i for i,r in enumerate(raw) if 'transfer'in r)
            altered=raw[:]
            tr=raw[i]['transfer']
            altered[i]=dict(raw[i],transfer=dict(tr,end=tr['end']+1))
            assert not preserved(raw,altered,length,'both')
            assert not handoff.substitution15.verify(*handoff.decode(altered,handoff.joined(*parts,0)[1]),altered)
        results[name]=item
    return results


def main():
    checks=controls()
    rows=[]
    for i,cfg in enumerate(PANEL['items']):
        record=run(*pair(cfg))
        rows.append(record)
        print(i+1,record['name'],record['first']['seed'],record['status'],
              {k:v['ms'] for k,v in record.get('offers',{}).items()},flush=True)
    result=dict(lock=LOCK,checkpoint=PANEL['player'],controls=checks,total=summarize(rows),rows=rows)
    for group in ('name','instrument','school'):
        result[group]={name:summarize([r for r in rows if r[group]==name]) for name in sorted(set(r[group] for r in rows))}
    print(result['total'],flush=True)
    (HERE/'results.json').write_text(json.dumps(result,sort_keys=True,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
