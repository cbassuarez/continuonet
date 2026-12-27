"""Replay the live closing gesture. Check corruptions in both its traces and contacts."""
import sys,json
from copy import deepcopy
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import earlier,pan
from contrast68 import get
from motion.audit import clock,start

def trial(row):
    from r068 import tie68
    slot=row['slots'][-1]
    at=start(slot)
    info=row['lines'][-1]['ending54']
    notes=list(pan.keys(row['rows']))
    ms=clock(row)
    assert info['mode']=='combined'
    tie68.verify(slot,info,notes,ms)
    last=info['times'][-1]
    first=info['times'][0]
    steady=info['tie68']['steady']
    broken={}
    def reject(kind,changes=None,rows=None,timer=ms):
        data=deepcopy(info)
        if changes:changes(data)
        try:tie68.verify(slot,data,notes if rows is None else rows,timer)
        except ValueError as e:broken[kind]=str(e)
        else:raise AssertionError('accepted '+kind)
    def alter(pred,op):
        i,=[j for j,(t,u,m,h)in enumerate(notes) if h==2 and pred(t,u,m)]
        other=notes.copy()
        other[i]=op(*other[i])
        return other
    def held(t,u,m):return t<at<u and m==steady
    reject('early lift',rows=alter(held,lambda t,u,m,h:(t,last+2,m,h)))
    reject('late entry',rows=alter(held,lambda t,u,m,h:(at,u,m,h)))
    reject('repeated tie',rows=notes+[(first,last,steady,2)])
    reject('missing ornament',rows=[n for n in notes if not(n[3]==2 and n[0]==last)])
    reject('broken grip',lambda r:r['tie68']['moving'].reverse())
    reject('lost voice',lambda r:r.update(principal=steady))
    reject('crossing',lambda r:r.update(aux=slot['voicing'][-1]))
    reject('detached',rows=alter(lambda t,u,m:t==first,lambda t,u,m,h:(t,info['times'][1],m,h)))
    reject('too slow',timer=lambda a,b:ms(a,b)*3.)
    reject('too fast',timer=lambda a,b:ms(a,b)*.5 if a in info['times']and b in info['times']else ms(a,b))
    # Keep trace and heard notes in agreement. The shape itself must still be checked.
    for name,j in [('wrong turn',-2),('no return',2)]:
        i=info['times'][j]
        new=info['pitches'][j+1]
        reject(name,lambda r:r['pitches'].__setitem__(j,new),
               alter(lambda t,u,m:t==i,lambda t,u,m,h:(t,u,new,h)))
    case=deepcopy(row)
    for mode in ('combined','flourish','neighbor'):
        assert not list(tie68.proposals(dict(structure=row['slots'],fingering={'assignments':row['rows']}),
                        {'ending':{'mode':mode}},mode,False))
    return dict(midi=case['raw'],rejected=broken)

if __name__=='__main__':
    stamp=earlier.init('068')
    rows=get('068')
    pairs={str(i)+'-'+str(seed):trial(next(r for r in rows if r['i']==i and r['arm']==str(seed)))
           for i,seed in ((0,670261),(1,670261),(0,670012))}
    (D/'integrity.json').write_text(json.dumps(dict(archive=stamp['after_sha256'],rows=pairs),indent=1)+'\n')
    print(len(pairs),[len(x['rejected'])for x in pairs.values()])
