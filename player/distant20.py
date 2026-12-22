"""Intervene only after two complete pass boundaries and a newer shake.
Same recent taps, same last two choices, same counts, same score and seed.
No intervention is involved in normal inference."""
from collections import Counter
import json,sys
from pathlib import Path
import numpy as np
import play,voice20,compare20,intervene20,assess10,assess15,pulse20
from unittest.mock import patch
class Distant(voice20.Player):
    placement_only=False
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.first20=None;self.done=False
    def segment(self,i,*args):
        super().segment(i,*args)
        if self.first20 is None and self.log[-1]['heard20']['beats']:
            heard=self.log[-1]['heard20']
            self.first20=(i,heard['beats'][0],self.descriptors[heard['voice']][1],self.window20[1])
    def prepare(self,i,protect):
        if self.first20 and not self.done:
            k,gs,desc,win=self.first20
            if (self.env.sl[i].cycle>=self.env.sl[k].cycle+2 and self.pulse20.count>=3
                and i-k>=4 and self.written20.last>k and self.past20.last>k):
                orig=self.pulse20.last.copy()
                for mem,key,target in [(self.written20,desc,1),(self.past20,win,2)]:
                    assert mem.events[k]==target and mem.last>k
                    recent=mem.events[-2:].copy()
                    mem.sums[target]-=1;mem.sums[0]+=1
                    mem.context[key][target]-=1;mem.context[key][0]+=1
                    mem.events[k]=0
                    assert mem.events[-2:]==recent
                # Flatten just the oldest profile without changing its
                # total time, number of beats, total count or latest profile.
                neutral=pulse20.profile([sum(gs)/len(gs)]*len(gs))
                if not self.placement_only:self.pulse20.total+=neutral-pulse20.profile(gs)
                assert np.array_equal(self.pulse20.last,orig)
                self.done=True
                self.env.tag['test20']=dict(source=k,cut=i,old_pass=self.env.sl[k].cycle+1,
                     change_pass=self.env.sl[i].cycle+1,completed=self.pulse20.count,unchanged_latest=orig.tolist())
        super().prepare(i,protect)

class Placement(Distant):
    placement_only=True

def test(name,cfg=None,kind=Distant):
    if cfg is None:cfg=compare20.prompts()[name]
    actual=play.perform(**cfg)
    with patch.object(voice20,'Player',kind):alternative=play.perform(**cfg)
    if 'test20'not in alternative:return dict(name=name,eligible=False)
    probe=alternative['test20'];i=probe['cut']
    a=intervene20.view(actual);b=intervene20.view(alternative)
    assert a[:i]==b[:i]
    for result in [actual,alternative]:
        stats=assess15.audit(result,result['right'])['stats']
        assert not any(stats[k]for k in ['missing','no_fingering','cadential_gaps','hard','hammer_pairs'])
    changed=[j for j in range(i,len(a))if a[j]!=b[j]]
    first=changed[0] if changed else len(a)-1
    diffs=[]
    for k in range(i,first+1):
        x,y=[np.array(r['voicelines'][k]['choice20']['signs'])for r in (actual,alternative)]
        diffs.append([k,float(abs(x-y).max())])
    result=dict(name=name,eligible=True,intervention=probe,equal_prefix=i,changed=changed,
        pitch_changes=[j for j in changed if sorted(m for m,x,y in a[j])!=sorted(m for m,x,y in b[j])],before_divergence=diffs,changes_in_probabilities=sum(v>0 for j,v in diffs))
    if changed:
        result.update(original=a[first],altered=b[first],first_changed_pass=actual['structure'][first]['cycle']+1,
                      beats=[r['voicelines'][first]['heard20']['beats']for r in [actual,alternative]])
    print(name,probe['old_pass'],probe['change_pass'],len(changed),result.get('first_changed_pass'),max(z for j,z in diffs),flush=True)
    return result
if __name__=='__main__':
    rows=[test(name)for name in ['passacaglia','ground','folie']]
    Path('results/distant20.json').write_text(json.dumps(rows,indent=1))
    assert any(r.get('changes_in_probabilities')for r in rows)
    assert any(r.get('changed')for r in rows)
