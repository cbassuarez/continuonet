"""Post hoc. Inspect outgoing/incoming contact deficits in unsuccessful proposals."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import p,D,read
def main(name,pin):
    bank=read(name)[0]
    assert bank['seal']==pin
    player=p.L/'round059'/name
    p.check(player.with_suffix('.zip'),pin);p.init(player)
    import reader,grips04
    from r054 import flow54,change54
    MS=960000
    def profile(frame,event,arg):
        if event!='return' or frame.f_code not in interesting:return
        loc=frame.f_locals
        if frame.f_code==grips04.feasible.__code__ and not arg:
            events=loc['events']
            if not any(e[4]=='tremolo' for e in events):return
            kb=loc['kb']
            deficits=[]
            for t,u,m,h,*_ in events:
                if m in kb.keys:
                    old=kb.keys[m]
                    reset=(kb.abs(t)-old['off'])/MS
                    gap=(kb.abs(t)-old['onset'])/MS
                    if reset<49 or gap<146:deficits.append([t,m,round(reset,2),round(gap,2)])
            result.append(dict(slot=loc['i'],failed_at=frame.f_lineno,deficits=deficits))
        elif frame.f_code==flow54.offer.__code__ and not arg:
            if loc.get('orders') is not None:
                result.append(dict(slot=loc['i'],offered=False,attempted=bool(loc.get('part')),carry=loc.get('incoming'),cycle=loc.get('cycle'),shape=loc.get('keys'),onsets=len(loc.get('onset',[]))))
        elif frame.f_code==change54.departure.__code__ and not arg:
            result.append(dict(no_departure=loc['mode']))
    interesting={f.__code__ for f in (grips04.feasible,flow54.offer,change54.departure)}
    chosen=[(8,'ordinary'),(8,'arc'),(9,'arc'),(13,'arc'),(2,'neighbor'),(3,'neighbor'),(20,'repeat'),(21,'repeat')]
    for (i,k,cfg),r in zip(p.jobs(),bank['rows'],strict=True):
        if (i,k) not in chosen:continue
        result=[]
        sys.setprofile(profile)
        try:performance=reader.chains(**cfg)
        finally:sys.setprofile(None)
        assert p.sha(reader.verified24(performance))==r['raw']
        print(i,k,json.dumps([x for j,x in enumerate(result) if x not in result[:j]]),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
