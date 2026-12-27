"""Separate masked, moving and genuinely vacant spans in the long-value discovery set."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round139'))
from listen139 import L,samples,read,run,verify

def one(c,w):
    import reader,keyaudit
    from r122 import speak122 as sp
    from r127 import space127
    native=sp.window
    trials=[]
    def trace(p,i,probe):
        applied=native(p,i,probe)
        e=p.env;s=e.sl[i]
        if not probe and s.event==w[0]:
            trials.append(dict(i=i,window=applied,approach=getattr(s,'approach',None),
                       arrival=getattr(s,'arrival',None),toEnd=getattr(s,'to_end',False),
                       masked=(i in p.meter_mask or i in p.hide_rhythm),
                       deny=i in p.deny15,omitted=i in p.omit,forced=bool(p.forced.get(i)),
                       atCad=i in p.kb.cad.land,startCad=i in p.kb.cad.starts,
                       restore=space127.allowed(p,i),carry=sorted(e.carry[i]),enter=sorted(e.enter[i]),
                       leave=sorted(e.leave[i]),prior=bool(sp.intent83.prior(i)),
                       protected=bool(s.part or e.score[s.event]['multi'] or getattr(s,'hemi',0)
                             or getattr(s,'sixth19',None) or getattr(s,'terminal',False)),
                       passage=bool(p.log[-1].get('passage113'))))
        return applied
    with patch.object(sp,'window',trace):
        p=reader.chains(**c)
    m=verify(p,c)
    r=trials[-1]
    line=p['voicelines'][r['i']]
    r.update(grip=line['grip'],action=line['action'],simple=bool(line.get('simplified')),
             speaking=bool(line.get('speaking')),florid=c['florid'],midi=m['midi'],n=len(trials),
             kinds=dict(Counter(n['kind'] for n in p['actions']if n['i']==r['i']and n['hand']=='R')))
    return r
def main():
    spec=run.init('140')
    rows=read('140','families')
    out={}
    for name,c,w in samples('families'):
        z=rows[name]
        if z['uncovered']<=3000 and not z['trial']:continue
        r=one(c,w);assert r['midi']==z['midi']
        r.update(uncovered=z['uncovered'],attacks=z['attack']['attacks'],length=z['duration'])
        out[name]=r
        print(name,round(r['uncovered']),r['action'],r['attacks'],
              {k:v for k,v in r.items()if v and k not in ('n','i','grip','action','attacks','midi','uncovered','length','kinds','florid','omitted')},r['kinds'],flush=True)
    run.write(L/'reasons140.json.gz',dict(source=spec['after_sha256'],rows=out))
if __name__=='__main__':main()
