"""Public controls on three exposed R048 plans, covering unchanged and accepted memory."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p

def read(cfg):
    v=p.reader.chains(**cfg)
    raw=p.keyaudit.decode(p.reader.verified50(v))
    return v,p.memory.observations(v,raw)

if __name__=='__main__':
    p.begin()
    rows=[]
    for index in (0,20,22):
        cfg=p.read(p.OUT/f'48-{index}.json')['cfg']
        base,seen=read(cfg)
        mem=base['round024']['memory42']
        for mode in ('held_up','held_down','crush','passing','alternate','redistribute','rise','even'):
            q,h=read(dict(cfg,stroke={'mode':mode}))
            log=q['strokes24']
            assert q['round024']['memory42']==mem and log['reference']==base['round024']['sha256']
            changed=[i for i,(x,y) in enumerate(zip(seen,h,strict=True)) if x!=y]
            if log['status']=='explicit':
                j=log['change']['event']
                assert changed in ([],[j])
                if mem['status']=='accepted':assert j>mem['event']
            else:
                j=None
                assert not changed
            recalculated={v['event']:v for v in p.memory.opportunities(q,[],h)}
            affected=[]
            for offer in mem['offers']:
                e=offer['event']
                if not changed or not e-offer['depth']<=j<e:continue
                # Offers after a winning change belong to the superseded plan.
                if mem['status']=='accepted' and e>mem['event']:continue
                rerun=recalculated.get(e)
                affected.append(dict(event=e,source=e-offer['lag'],before=offer,after=rerun))
            rows.append(dict(id=index,mode=mode,memory=mem['status'],status=log['status'],event=j,changed=changed,affected=affected))
            print(index,mode,log['status'],j,changed,len(affected),flush=True)
    (p.OUT/'gestures.json').write_text(p.dump(rows)+'\n')
