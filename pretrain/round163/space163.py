"""What if a three-key block gathers existing attacks instead of adding them?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from screen163 import *
from collections import defaultdict
def study(rows):
    out={}
    for kind,size,block,tail in [('return',6,False,32),('short',6,False,2),
              ('insert',7,True,32),('eight',8,True,32),('replace',9,True,32),('release',9,True,2)]:
        result=defaultdict(Counter)
        for k,r in rows.items():
            if not r.get('slots'):continue
            a=result[r['mode']]
            times=[]
            for s in r['slots']:
                pool=[w for l,w in opportunities(s,block,strokes=size,tail=tail) if l=='available']
                if not pool:continue
                times.append(s['s'])
                a.update(grips=1,positions=len(pool),
                         earlier=int(any(v['original'][0]==v['original'][-1]for v in pool)),
                         full=int(len(set(x%12 for x in s['grip'])|{s['bass']%12})==3))
            if times:a.update(readings=1,different=int(max(times)>min(times)+1))
        out[kind]=dict(result)
    return out
if __name__=='__main__':
    X=load()
    assert json.loads((D/'capacity.json').read_bytes())==analyze(X)
    comp=study(X)
    path=D/'space.json'
    if not path.exists():path.write_text(json.dumps(comp,sort_keys=True,indent=1)+'\n')
    assert json.loads(path.read_bytes())==comp
    for kind,d in comp.items():print(kind,[(k,x['readings'],x['grips'],x['different'],x['full'])for k,x in d.items()])
