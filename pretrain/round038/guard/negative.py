"""Reconstruct frozen R037 witnesses from ticks, then damage each in isolation."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import panel


def reconstruct(p,slot,route):
    import assess10,guard
    from r024.strokes import strokes24
    q=deepcopy(p)
    rows=route['notes']
    key=(rows[0][0],rows[-1][1],rows[0][2],2)
    act=guard.actions(q)[key]
    finger=guard.hands(q)[key]
    q['actions'].remove(act)
    assignments=q['fingering']['assignments']
    assignments.remove(finger)
    assert act['i']==slot and finger['finger']==route['fingers'][0]
    for j,(a,b,m) in enumerate(rows):
        q['actions'].append(dict(act,on=a/960,end=b/960,m=m,kind='offline-check'))
        assignments.append(dict(finger,tick=a,end=b,pitch=m,finger=route['fingers'][j%2]))
    q['actions'].sort(key=lambda r:r['on'])
    assignments.sort(key=guard.key)
    q['events']=strokes24._event_rows(q)
    midi=assess10.encode(q)
    assert panel.sha(midi)==route['midi']
    return q,midi


def broken(p,q,old,new,spec,stats):
    import guard
    s=spec['slot']
    x=guard.changed(p,q,old,new,spec)
    t,z=x['join'],x['end']
    seen=[]
    def expect(reason,test):
        try:
            test()
        except guard.Invalid as err:
            assert str(err)==reason,(reason,str(err))
            seen.append(reason)
        else:
            raise AssertionError(reason)
    def replace(note,reason,**kwargs):
        a,b,m,h=note
        revised=(kwargs.get('on',a),kwargs.get('off',b),kwargs.get('pitch',m),h)
        ns=sorted([n for n in new[0] if n!=note]+[revised])
        expect(reason,lambda:guard.changed(p,q,old,(ns,*new[1:]),spec))
    first,aux,last=[(*n,2) for n in x['notes']]
    replace(first,'outer contacts',on=first[0]+1)
    replace(first,'early arrival',off=x['probe'])
    replace(first,'principal release',off=first[1]-1)
    replace(aux,'neighbor timing',off=aux[1]+1)
    replace(last,'outer contacts',off=last[1]-1)
    replace(x['held'],'common tone',off=t)
    replace(x['other'],'one host',off=x['other'][1]-1)
    replace(next(n for n in new[0] if n[3]==0 and n[0]==t),'bass',off=t+1)
    future=next(n for n in new[0] if n[3]==2 and n[0]>=z)
    replace(future,'later',off=future[1]-1)
    note=next(n for n in new[0] if n[0]<t and n[1]<t)
    replace(note,'earlier or left',off=note[1]-1)
    bad=list(new[1])
    bad[0]=(bad[0][0],bad[0][1]+1)
    expect('clock',lambda:guard.locks(p,q,old,(new[0],bad,new[2])))
    def modify(row,field,value,why):
        origin=row[field]
        row[field]=value
        expect(why,lambda:guard.changed(p,q,old,new,spec))
        row[field]=origin
    hands=guard.hands(q)
    modify(hands[aux],'finger',hands[first]['finger'],'neighbor finger')
    modify(hands[x['held']],'finger',0,'finger or transfer elsewhere')
    modify(p['round024'],'omit',[s],'omitted')
    modify(p['voicelines'][s],'prior',[1],'committed line')
    # A changed contour in the wrong principal octave also fails a pitch check.
    replace(aux,'diatonic step',pitch=aux[2]+12)
    wrong=next(n for n in range(60,72) if (n-p['structure'][s]['b'])%12==
        7-(p['structure'][s]['degrees'][3]-p['structure'][s]['b'])%12)
    replace(aux,'opposite third',pitch=wrong)
    # No forged "declined" on a modified schedule or "played" on an identical schedule.
    import assess10
    src=assess10.encode(p)
    q['round024']['answer38']=dict(status='declined')
    expect('status vs MIDI',lambda:guard.check(p,src,q,assess10.encode(q),spec))
    q['round024']['answer38']=dict(status='played')
    expect('status vs MIDI',lambda:guard.check(p,src,q,src,spec))
    del q['round024']['answer38']
    assert guard.changed(p,q,old,new,spec)==x
    stats.update(seen)


def main():
    jobs=panel.sources()
    panel.enter(panel.R36)
    import guard,keyaudit
    stats=Counter()
    controls=sites=passes=0
    for j in jobs:
        obj=panel.read(panel.OUT/panel.R36.name/(j['name']+'.None.gz'))
        p=obj['piece']
        data=bytes.fromhex(obj['midi'])
        old=guard.physical(p,data)
        controls+=1
        for spec in j['tests']:
            choices=spec.get('options',[])
            sites+=bool(choices)
            for route in choices:
                q,midi=reconstruct(p,spec['slot'],route)
                new=keyaudit.decode(midi)
                guard.locks(p,q,old,new)
                result=guard.changed(p,q,old,new,spec)
                assert all(result[k]==route[k] for k in ('role','sign','notes','fingers'))
                broken(p,q,old,new,spec,stats)
                passes+=1
    assert (controls,sites,passes)==(52,42,72)
    report=dict(controls=controls,sites=sites,strict_witnesses=passes,rejected=stats,
                tested=panel.sha((panel.HERE/'guard.py').read_bytes()))
    (panel.HERE/'negative.json').write_text(json.dumps(report,indent=1)+'\n')
    print(report)


if __name__=='__main__':
    main()
