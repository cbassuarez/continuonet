"""Record all provisional finish differences without changing their disposition."""
from pathlib import Path
from collections import Counter
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import positive as follow
import proof as f
import run


def main(path):
    seal=f.enter(path)
    from r024.ledger24 import fingerprint
    from r042.memory42 import protected
    base=json.loads(follow.REF.read_bytes())['rows']
    report={}
    for title,jobs in follow.tasks():
        prev=None
        for cfg,old in zip(jobs,base[title],strict=True):
            p,v,row=run.one(cfg,prev,old)
            prev=v['trace']['after'] if v['trace'] else None
        i=follow.ending(p)
        assert i==old['finish']<len(p['bass'])
        t=round(960*p['bass'][i][1])
        def ending(view):
            return [n for n in view['assignments'] if n['end']>t]
        a,b=ending(old),ending(v)
        keys=lambda xs:set(map(f.note,xs))
        changes=dict(status=row['status'],midi=row['midi'],start=i,
                     protected=all(j in protected(p) for j in range(i,len(p['bass']))),
                     prior_count=len(a),now_count=len(b),removed=len(keys(a)-keys(b)),
                     added=len(keys(b)-keys(a)),same_witness=Counter(map(fingerprint,a))==Counter(map(fingerprint,b)))
        report[title]=changes
        print(title,changes['protected'],changes['removed'],changes['added'],changes['same_witness'],flush=True)
    result=dict(seal=seal,ref=f.sha(follow.REF.read_bytes()),script=f.sha(Path(__file__).read_bytes()),rows=report)
    (f.HERE/(seal[:12]+'-finish.json')).write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':main(sys.argv[1])
