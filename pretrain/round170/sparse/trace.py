"""Collect only the compact verified traces needed for contour analysis."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercises import run,L,panel,snap,digest
from collections import Counter
def scan():
    run.init('165')
    from r122 import speak122
    import reader
    original=speak122.before
    storage={}
    def watch(p,i,ev):
        proposed=original(p,i,ev)
        e=p.env;r=p.log[-1];z=e.sl[i]
        if r.get('keys'):
            storage[i,tuple(r['keys']),tuple(r.get('onsets',()))]=dict(
                cad=i in p.kb.cad.starts or i in p.kb.cad.land,deny=i in p.deny15,
                further=i+1>=len(e.sl)or bool(getattr(z,'approach',None)or getattr(z,'arrival',None)),
                mask=bool(i in p.omit or i in p.level or i in p.meter_mask or i in p.forced),
                targets=sorted(set(e.enter[i])|e.carry[i]|e.leave[i]),origin=r.get('prior'),
                plan=proposed,lo=p.a)
        return proposed
    speak122.before=watch
    inputs=list(panel('dev'))
    rows={}
    for n,(key,c)in enumerate(inputs):
        storage.clear()
        try:q=reader.chains(**c)
        except ValueError as e:
            rows[key]=dict(error=str(e)[:120]);continue
        value,_=snap(q,c)
        slots=[]
        for i,(slot,r)in enumerate(zip(value['slots'],q['voicelines'])):
            if not r.get('keys'):continue
            data=storage.get((i,tuple(r['keys']),tuple(r.get('onsets',()))))
            slots.append(dict(i=i,role=slot['role'],ms=slot['ms'],path=slot['grip'],pcs=slot['pcs'],b=slot['bass'],
               family=r.get('family'),kind=r.get('type'),action=slot['action'],steps=r.get('steps'),keys=r['keys'],
               fork=r.get('fork'),on=r.get('onsets'),tags=slot['tags'],details=data,contacts=slot['contacts']))
        rows[key]=dict(seed=c['seed'],midi=value['midi'],slots=slots)
        if n%15==14:print(n+1,flush=True)
    run.write(L/'native.json.gz',dict(rows=rows,inputs=digest(inputs)))
    print('issued',sum('slots'in r for r in rows.values()),len(rows))
if __name__=='__main__':scan()
