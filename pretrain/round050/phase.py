"""Test one specific onset conditional on two attacks within the same pulse."""
import json,math
from pathlib import Path
from statistics import mean
D=Path(__file__).resolve().parent
def mean_or_none(xs):
    x=list(xs)
    return mean(x) if x else None

def counts(rows,j,phase):
    return tuple(sum(r['position'][j].get(name,0) for r in rows) for name in ('pulses','two',phase))

def score(ref,test,phase):
    out={}
    for tag,r in test.items():
        subset=[v for k,v in ref.items() if k!=tag and tag!=k+'-keys']
        n,t,h=map(sum,zip(*(counts([r],j,phase) for j in range(len(r['position'])))))
        row=out[tag]=dict(title=r['label'],author=r['composer'],role=r['role'],pulses=n,two=t,hits=h)
        if t==0:continue
        for method in ('all','author_out'):
            pooled=[v for v in subset if method=='all' or v['composer']!=r['composer']]
            title=[v for v in pooled if v['label']==r['label']]
            if not title:continue
            row[method]=dict(pooled=0.,named=0.)
            for j in range(len(r['position'])):
                _,m,k=counts([r],j,phase)
                _,all_n,all_x=counts(pooled,j,phase)
                _,nn,nx=counts(title,j,phase)
                base=(1+all_x)/(2+all_n)
                predicted=(nx+4*base)/(nn+4)
                for arm,p in [('pooled',base),('named',predicted)]:
                    row[method][arm]-=(k*math.log(p)+(m-k)*math.log1p(-p))/t
    return out

def main():
    data=json.loads((D/'events.json').read_bytes())
    report={}
    for family,phase in (('CP','1/2'),('SG','2/3')):
        subset={k:v for k,v in data.items() if v['label'] in family}
        ref={k:v for k,v in subset.items() if v['partition']=='fit'}
        out=report[family]=dict(phase=phase)
        for key in ('fit','external','supplement','other','sensitivity'):
            panel={k:v for k,v in subset.items() if v['partition']==key}
            table=score(ref,panel,phase)
            out[key]=dict(table=table,summary={})
            for code in family:
                group=[v for v in table.values() if v['title']==code]
                if not group:continue
                stats=dict(works=len(group),contributing=sum(bool(v['two']) for v in group),
                           two=sum(v['two'] for v in group),hits=sum(v['hits'] for v in group))
                for c in ('all','author_out'):
                    stats[c]={arm:mean_or_none(v[c][arm] for v in group if c in v) for arm in ('pooled','named')}
                out[key]['summary'][code]=stats
                print(key,code,stats['two'],stats['hits'],[round(a,3) if a else '-' for c in ('all','author_out') for a in stats[c].values()])
    (D/'phase.json').write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':main()
