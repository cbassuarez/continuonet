"""Retain grouped exposures and scalar responses only. Keep the score in memory."""
import sys,json
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
from fractions import Fraction as F
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from parts import parts

def observe(info,bars):
    simple=info['meter']=='3/4'
    pulses=3 if simple else 2
    unit=F(3,pulses)
    counts=Counter()
    cells=defaultdict(Counter)
    seen=set()
    previous=None
    for meter,notes,error,cut in bars:
        if error or cut or meter!=info['meter']:
            previous=None
            continue
        counts['complete']+=1
        counts['active_bars']+=int(any(f for a,b,m,f in notes))
        for beat in range(pulses):
            counts['pulses']+=1
            t=beat*unit
            sounding={m for a,b,m,f in notes if a<=t<b}
            fresh={m for a,b,m,f in notes if a==t and f}
            if not sounding:
                previous=None
                continue
            top=max(sounding)
            counts['occupied']+=1
            counts['top_sum']+=top
            counts['simultaneous']+=len(sounding)>1
            counts['continuing']+=bool(sounding-fresh)
            if top not in fresh:
                previous=None
                continue
            counts['top_fresh']+=1
            if previous is not None:
                high,multi,extras,detail=previous
                delta=abs(top-high)
                context=(beat+1,multi,int(len(sounding)>1),extras)
                key=(context,detail,tuple(sorted(m-high for m in sounding)),tuple(sorted(m-high for m in fresh)))
                where=cells[context]
                where['total']+=1
                where['near']+=delta<=2
                where['repeat']+=delta==0
                where['motion']+=delta
                if key not in seen:
                    seen.add(key)
                    where['unique']+=1
                    where['near_unique']+=delta<=2
            # Start/release offsets clipped to the previous pulse. Include simultaneous
            # and interior voices, expressed from the anchored top for transposition.
            detail=tuple(sorted((max(0,a-t),min(b-t,unit),m-top,a<t or not f)
                          for a,b,m,f in notes if a<t+unit and b>t))
            previous=(top,int(len(sounding)>1),int(any(t<a<t+unit and f for a,b,m,f in notes)),detail)
    total=sum(c['total'] for c in cells.values())
    assert 0<total<=counts['top_fresh']<=counts['occupied']<=counts['pulses']
    totals={k:sum(c[k] for c in cells.values()) for k in ('total','near','repeat','motion','unique','near_unique')}
    totals.update(counts)
    sums={k:totals.pop(k) for k in ('top_sum','motion')}
    totals['mean_top']=round(sums['top_sum']/totals['occupied'],4)
    totals['mean_motion']=round(sums['motion']/total,4)
    return dict(info={k:info[k] for k in ('work','composer','role','label','meter')},summary=totals,
           cells=[[*ctx,c['total'],c['near'],c['unique'],c['near_unique']] for ctx,c in sorted(cells.items())])

def main():
    out=dict(pins={n:sha256((D/n).read_bytes()).hexdigest() for n in ('sources.json','parts.py','CONTINUITY.md','observe.py')},works={})
    for k,info,bars in parts():
        row=out['works'][k]=observe(info,bars)
        print(k,info['work'],row['summary']['total'],flush=True)
    (D/'counts.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main()
