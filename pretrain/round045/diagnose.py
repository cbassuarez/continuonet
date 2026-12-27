from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from contextlib import ExitStack
import os,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inventory as inv
D,L=inv.D,inv.L

def cases():
    for label,where,ids in [('replay',D.parent/'round043/transfer/panel.json',[17,72,73,74,75,90,91,92,95]),
       ('fresh44',D.parent/'round044/unseen/panel.json',[4,5,6,7,24,25])]:
        panel=json.loads(where.read_bytes())
        for i in ids:yield (label,i,panel[i]['cfg'])
    wanted={(v['panel'],v['index']) for v in json.loads((D/'screen.json').read_bytes())['items']}
    for pair in inv.pairs():
        label,i=pair['panel'],pair['index']
        if (label,i) in wanted:yield (label,i,pair['cfg'])
def init(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader

def once(item):
    from r045 import turn45 as t
    import reader
    label,index,cfg=item
    original=t.plan
    errs=[]
    def capture(fn):
        def do(*a,**kw):
            try:return fn(*a,**kw)
            except Exception as e:errs.append([fn.__name__,str(e)[:120]]);raise
        return do
    def attempt(source,p,*extra):
        before=p['round024']['sha256']
        q=original(source,p,*(capture(fn) for fn in extra))
        assert before==p['round024']['sha256']
        return q
    with ExitStack() as scope:
        for fn in ([t.fit,t.verify]+([t.revision] if hasattr(t,"revision") else [])):
            scope.enter_context(patch.object(t,fn.__name__,capture(fn)))
        scope.enter_context(patch.object(t,'plan',attempt))
        q=reader.chains(**cfg)
        reader.verified45(q)
    trace=q['round024']
    return dict(label=label,index=index,errs=errs,older='return40' in trace,plan=trace.get('turn45'),midi=trace['sha256'])
if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    jobs=list(cases())
    out=L/('pilot-'+player.name+'.jsonl')
    with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(player,)) as pool:
        with out.open('w') as f:
            for row in pool.map(once,jobs):
                print(json.dumps(row,default=lambda x:x.item()),file=f,flush=True)
                print(row['label'],row['index'],bool(row['plan']),row['older'],row['errs'][:2],flush=True)
