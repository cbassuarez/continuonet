"""Count audible left events, independent positions and controls."""
from pathlib import Path
from collections import defaultdict
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel104 import *
def counts():
    groups=defaultdict(Counter);times=[];spaces=[]
    for (label,c,old),(tag,s,new)in zip(read('095'),read('104'),strict=True):
        assert label==tag and c==s
        name,j,phase,strength=tag
        what=[name,phase,c['instrument'],'all']
        if name in dict(presets()):what+=['panel',str(strength)]
        if strength==0:what+=['off']
        if c['passes']>1:what+=['multiple']
        for group in what:groups[group]['attempts']+=1
        if 'failed'in old or 'failed'in new:
            assert 'failed'in old and 'failed'in new
            for group in what:groups[group]['unread']+=1
            continue
        for k in ('signature','right','clock','notes','join'):assert old[k]==new[k],(label,k)
        turns=new['turns']
        assert (old['midi']!=new['midi'])==bool(turns)
        if turns:assert old['midi']==turns[0]['reference']
        assert old['contacts']+2*len(turns)==new['contacts']
        for group in what:
            sums=groups[group]
            sums['playable']+=1
            sums['written']+=len([x for x in c['text'].split() if x!='|'])*c['passes']
            sums['changed']+=bool(turns)
            sums['gestures']+=len(turns)
            for r in turns:
                sums['below'if r['aux']<r['pitch']else'above']+=1
                sums['delayed'if r['wait']else'immediate']+=1
                sums['refingered']+=r['original_finger']!=r['fingers'][0]
        times.extend(r['gaps'] for r in turns)
        spaces.extend(r['tail'] for r in turns)
    for control in ('off','organ','0.5'):
        assert groups[control]['playable']>=16 and groups[control]['gestures']==0
    periods=lambda x:[round(min(x),3),round(max(x),3)]
    return dict(groups={k:dict(v)for k,v in groups.items() if v},ms=dict(attack=[periods(v)for v in zip(*times)],tail=periods(spaces)))
def ceilings():
    from r104 import bass104
    counts=defaultdict(Counter)
    jobs=list(observations())
    for name,gate in [('none',0),('constant',.18),('rich',.32),('florid',.64),('all',1)]:
        with patch.object(bass104,'intensity',return_value=gate):
            for (ground,i,mode),c,p in jobs:
                if 'failed'in p:continue
                if bass104.offer(p,c)['round024'].get('bass104'):
                    counts[name]['all']+=1
                    counts[name][ground]+=1
                counts[name]['attempts']+=1
    return counts
if __name__=='__main__':
    spec=run.init('104')
    a=dict(archive=spec['after_sha256'],transport=adapter()[1],**counts(),fixed=ceilings())
    save(D/'audit.json',a);print(a['groups']['all'],a['ms'])
