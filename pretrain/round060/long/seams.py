"""Read back the last four real positions before each crossing."""
from pathlib import Path
import json,sys
from collections import Counter
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import read,clock,hits,p,D
spec=json.loads((D.parent/'candidate.json').read_bytes())
sys.path.insert(0,str(p.OUT.parent/spec['source']))
from r060 import motion60
bank=read(spec['source'])[0]
allcells=Counter();seams=[];wide=[];same=[];modes=Counter();retries=[]
for row,(_,_,cfg) in zip(bank['rows'],p.jobs(),strict=True):
    tr=row['trace'];roll=tr.get('roll')
    if not roll:continue
    if tr['attempts']:retries.append([row['i'],row['arm'],tr['attempts'],roll.get('compact',False)])
    prev=None
    ms=clock(row)
    ns=p.keys(row['rows'])
    seen=[]
    for slot,line in zip(row['slots'],row['lines'],strict=True):
        if 'flow54' not in line:continue
        part=line['flow54']
        real=hits(ns,slot)
        tick=[round(ms(0,t)*960000) for t,u,m in real]
        pitch=[m for t,u,m in real]
        seen.extend(tick)
        assert seen[-4:]==part['carry59'][2]
        if part['mode']=='wave':
            w=part['expanded']
            allcells['moving' if w else 'grip']+=1
            wide.append(max(pitch)-min(pitch))
            same.extend(x==y for x,y in zip(pitch,pitch[4:]))
            if w:
                assert max(pitch)>max(slot['voicing']) or part.get('outgoing')
        if prev:
            due,index,tail=prev['carry59']
            scale=next(mpb for t,mpb in reversed(row['tempo']) if t<=real[0][0])
            assert abs(tick[0]-due)<=scale/2+.01
            hist=[] if (part.get('incoming')or{}).get('kind')=='repeat' else tail+[tick[0]]
            past=[(b-a)/960000000 for a,b in zip(hist,hist[1:])]
            args=(cfg['seed'],roll['event'],roll['mode'],index)
            estimated=motion60.gap(*args,past)
            reset=motion60.gap(*args,[])
            error=tick[1]-due-round(estimated*960000000)
            assert abs(error)<=scale/2+.01
            modes['repeat' if not past else 'carry']+=1
            seams.append(dict(index=row['i'],arm=row['arm'],event=slot['event'],reset=not past,
                  errorMs=round(error/960000,5),effectMs=round((estimated-reset)*1e3,4)))
        prev=part
carried=[abs(r['effectMs']) for r in seams if not r['reset']]
summary=dict(seams=len(seams),history=modes,maxErrorMs=max(abs(r['errorMs'])for r in seams),
    medianDifferenceMs=median(carried),overOneMs=sum(v>1 for v in carried),waveCells=allcells,
    medianSpan=median(wide),repeatsFourLater=round(sum(same)/len(same),4),recoveries=retries)
print(summary)
(D/'seams.json').write_text(json.dumps(dict(summary=summary,readings=seams),indent=1)+'\n')
