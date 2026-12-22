"""Gasparini VI, p. 24. An arranged example of the compound form in four."""
import sys
from clausula_hands import (rank,put,assess10,keyaudit,notes,figcheck,sonority9,fingers,
                             item,organize,OUT,save,rendered,store,r,record,Q)
from schulenberg import study
from closing_roles import instruction,options
from listen import gain
from plates import substitution15

def ground(lead):
    p=study('D3:53*2 G2:53*2 | A2:5#3-64-54-7#3*4 | D3:53*4','Dm',[4,4],72)
    def q(m,a,b):item(p,m,a,b)
    q(62,0,3.94);q(65,.04,1.95);q(69,.1,.87);q(70,.89,1.35);q(69,1.38,1.92)
    q(67,2,3.90);q(70,2,3.04);q(69,3.06,3.41);q(70,3.43,3.96)
    # The octave moves to the seventh, which takes the third of the tonic.
    q(69,4.04,6.94);q(67,7,7.93);q(65,8,11.8)
    q(64,4,4.945);q(65,5,5.945);q(64,6,7.91)
    q(73,4,4.95);q(74,5,7)
    info=dict(rule=instruction('close',owns_line=lead,trill=True))
    if info['rule']['layer']:
        _,sec=record.clock(p)
        d=info['approach']=rank(sec(8)-sec(7),74,1,True,True,False,max_moves=8,triple=False)
        put(p,d,7,8)
    else:q(73,7,8)
    q(74,8,11.8);q(69,8.16,11.76)
    organize(p)
    data=assess10.encode(p)
    ns,tm,ppq=keyaudit.decode(data)
    assert sorted(map(tuple,ns))==notes(p)
    assert not figcheck.check(p['expanded'],p['sig'],p['events'],.01)['misses']
    report=sonority9.analyze(data,p)
    assert not report['alerts'] and not report['summary']['weak']
    assert report['summary']['resolutions']==3 and not report['summary']['unresolved']
    info.update(report=report['summary'],figures=p['expanded'])
    for onset,m in [(4,73),(5,74),(6,64),(7,67),(7,73),(8,65),(8,74)]:
        assert any(a==onset*Q and k==m and h==2 for a,b,k,h in ns)
    info['fingers']=len(fingers(data)['assignments'])
    return p,data,info


def main():
    items={k:ground(k=='lead') for k in ('lead','support')}
    assert [x for x in notes(items['lead'][0]) if not 7*Q<=x[0]<8*Q]==[
            x for x in notes(items['support'][0]) if not 7*Q<=x[0]<8*Q]
    print(items['lead'][2]['approach']['choice'])
    if '--render' in sys.argv:
        target=OUT/'compound';target.mkdir(exist_ok=True)
        audio={k:rendered(p,data) for k,(p,data,info) in items.items()}
        g=gain(list(audio.values()))
        for k,(p,data,info) in items.items():
            (target/(k+'.mid')).write_bytes(data)
            info['audio']=store(target/k,audio[k]*g,True)
            save(target/(k+'.json'),info)


if __name__=='__main__':main()
