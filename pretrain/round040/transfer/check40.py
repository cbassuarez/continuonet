"""Compare ordinary output with the sealed R039 capture, independently of return40."""
from fractions import Fraction
from pathlib import Path
import json
import sys
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from candidate import ARCHIVE,DEST,LOCK,NAME,REFERENCE
from capture import HERE,LOCAL,ROOT,BASIC,digest,encode,checked,init,inspect
import baseline

UNIT=960*1000


def millis(tempo,t):
    total=0
    for i,(x,rate) in enumerate(tempo):
        if x>=t:break
        end=min(t,tempo[i+1][0]) if i+1<len(tempo) else t
        total+=(end-x)*rate
    return total/UNIT


def times(a):
    return round(960*a['on']),round(960*a['end'])


def press(a):
    return (*times(a),a['m'],2)


def keyboard(p):
    result={(n['tick'],n['end'],n['pitch'],n['track']):n for n in p['assignments']}
    assert len(result)==len(p['assignments'])
    return result


def validate_route(job,base,trace,route):
    i=route['slot']
    assert i-1 in base['ground']['held'] and i not in base['omit']
    s=base['structure'][i]
    assert i+1<len(base['structure']) and s['part']==0
    start=round(s['t']*960)
    stop=round((s['t']+s['d'])*960)
    probe=start+(stop-start)//5
    src=base['initial']
    role=route['role']
    rank,earlier=route['rank'],route['source_rank']
    assert role in (3,5)
    part=route['original']
    assert part==trace['strikes'][str(i)][earlier] and len(part)>=3
    previous=src['structure'][i]['voicing'][earlier]
    assert previous==part[0][0]==part[-1][0]
    assert previous%12==s['degrees'][str(role)]==src['structure'][i]['degrees'][str(role)]
    keys={(n['m'],*times(n)):n['kind'] for n in src['actions'] if n['hand']=='R' and n['i']==i}
    kinds=[keys[tuple(k)] for k in part]
    assert any(k not in BASIC for k in kinds)
    held=[n for n in base['notes'] if n[3]==2 and n[0]<start<n[1]]
    moving=[n for n in base['actions'] if n['hand']=='R' and n['i']==i]
    assert len(held)==1 and len(moving)==2
    assert held[0][2]%12==s['b']%12 and held[0][2] in s['voicing']
    assert all(n['kind'] in BASIC for n in moving)
    host,=[n for n in moving if n['m']==s['voicing'][rank]]
    support,=[n for n in moving if n!=host]
    a,b=times(host)
    home=host['m']
    assert b<=stop and host['event']==host['through'] and (home-previous)%12==0
    assert support['m']%12==s['degrees'][str(8-role)]
    bass,=[v for v in base['notes'] if v[0]==start and v[3]==0 and v[2]==s['b']]
    assert all(x<=probe<y for x,y,_,_ in (held[0],bass,press(host),press(support)))
    # A minor-key dominant has diatonic distances 0 1 3 5 7 8 10.
    # Its written raised third replaces the minor inflection.
    scale=[0,1,4 if job['degree']=='V' else 3,5,7,8,10]
    steps=[0]
    for (m,x,y),(v,t,u) in zip(part,part[1:]):
        assert x<y<=t<u and 1<=abs(v-m)<=2
        direction=1 if v>m else -1
        assert scale[(scale.index((m-s['b'])%12)+direction)%7]==(v-s['b'])%12
        steps.append(steps[-1]+direction)
    assert steps==route['steps']
    delta=route['shift']
    notes=route['notes']
    assert len(notes)==len(part) and 4*abs(delta)<=stop-start
    assert all(not(start<x<stop) for x,rate in base['clock'])
    rate=next(v for x,v in base['clock'][::-1] if x<=start)
    joint=max(a,times(support)[0])
    settles=max(probe+1,joint+round(150*UNIT/rate))
    support_end=min(held[0][1],bass[1],times(support)[1])
    latest=min(b-round(100*UNIT/rate),support_end-1)
    lower,upper=settles-part[0][2],latest-part[-1][1]
    assert lower<=upper and delta==max(lower,min(upper,0))
    assert notes[0][1]>=settles and notes[-1][0]<=latest
    for j,((m,x,y),(t,u,v)) in enumerate(zip(part,notes,strict=True)):
        assert v-home==m-previous and t<u
        assert t==(x+delta if j else a) and u==(y+delta if j+1<len(part) else b)
        if v!=home:
            assert v%12 not in s['pcs']
            chord=list(s['voicing'])
            chord[rank]=v
            assert chord==sorted(set(chord)) and chord[-1]-chord[0]<=12
            assert max(s['b']+1,35)<=v<=84
    return dict(slot=i,role=role,rank=rank,source_rank=earlier,pitch=home,source_pitch=previous,
                octave=(home-previous)//12,source_kinds=sorted(set(kinds)),steps=steps,
                ticks=delta,shift_ms=round(delta*rate/UNIT,3),length=stop-start,strokes=len(notes),
                settled_ms=round((notes[0][1]-joint)*rate/UNIT,3),final_ms=round((b-notes[-1][0])*rate/UNIT,3),
                exact_internal=delta==0,exact_outer=(part[0][1],part[-1][2])==(a,b),
                phase=next(v['kind'] for v in base['audit']['joins'] if v['slot']==i),
                held=held[0],host=press(host),support=press(support),start=start)


def changed(job,base,new,route,proof):
    import substitution15
    i=proof['slot']
    lo=proof['start']
    assert new['audit']['complete'] and new['complete'] is True and base['audit']['complete']
    assert not new['unresolved'] and not new['unprepared'] and not new['parallels']
    assert not any(v['faults'] for v in new['details'])
    assert all(r['i'] not in new['omit'] or r['hand']!='R' or r['kind'] in BASIC for r in new['actions'])
    assert new['tuning_exact']
    old_keys,new_keys=keyboard(base),keyboard(new)
    assert base['clock']==new['clock']
    for k in ('held','support'):
        key=tuple(proof[k])
        assert old_keys[key]==new_keys[key]
    def fixed(p):
        return [r for r in p['actions'] if r['hand']!='R' or times(r)[0]<lo]
    assert fixed(base)==fixed(new)
    def earlier_keys(keys):
        return {k:r for k,r in keys.items() if k[3]!=2 or k[0]<lo}
    assert earlier_keys(old_keys)==earlier_keys(new_keys)
    def later(p):
        return [n for n in p['actions'] if n['hand']=='R' and n['i']>i]
    later_count=0
    drift=0.
    later_fingers=later_transfers=0
    for old,now in zip(later(base),later(new),strict=True):
        assert dict(old,on=now['on'],end=now['end'])==now
        later_count+=int(old!=now)
        for a,b in zip(times(old),times(now)):
            drift=max(drift,abs(millis(new['clock'],a)-millis(new['clock'],b)))
        previous=old_keys[press(old)]
        current=new_keys[press(now)]
        later_fingers+=int(previous['finger']!=current['finger'])
        later_transfers+=int(previous.get('transfer')!=current.get('transfer'))
    assert drift<=90.000001 and abs(route['later_ms']-drift)<=.000501
    assert later_count==route['retimed']
    original=old_keys[proof['host']]
    assert 'transfer' not in original
    landed=[n for n in new['actions'] if n['hand']=='R' and n['i']==i]
    other,=[n for n in base['actions'] if n['hand']=='R' and press(n)==proof['support']]
    landed.remove(other)
    assert [[*times(n),n['m']] for n in landed]==route['notes']
    assigned=[new_keys[press(n)] for n in landed]
    fingers=[n['finger'] for n in assigned]
    assert all('transfer' not in n for n in assigned)
    assert fingers==route['fingers']==[fingers[0]+s for s in proof['steps']]
    assert original['finger']==route['previous']
    if fingers[0]!=original['finger']:
        # Independently exhaust all nearer principal choices with other fingers frozen.
        raw=([tuple(v) for v in new['notes']],new['clock'],960)
        for f in range(1,6):
            if abs(f-original['finger'])>=abs(fingers[0]-original['finger']):continue
            proposed={press(n):f+step for n,step in zip(landed,proof['steps'],strict=True)}
            if min(proposed.values())<1 or max(proposed.values())>5:continue
            trial=[dict(n,finger=proposed[k]) if k in proposed else n for k,n in new_keys.items()]
            assert not substitution15.verify(*raw,trial)
    assert len(new['notes'])-len(base['notes'])==len(landed)-1
    return dict(**proof,fingers=fingers,previous=original['finger'],retimed=later_count,
                later_ms=route['later_ms'],later_fingers=later_fingers,later_transfers=later_transfers,
                added=len(landed)-1)


def check(k,job,base,new):
    assert k==new['index']==base['index'] and new['status']==base['status']=='played'
    assert json.loads(encode(inspect(job,new)))==new['audit']
    tr=new['return_trace']
    assert tr['ordinary']==base['midi'] and tr['assignments']==base['fingers']
    for key in ('initial','score','structure','clock','ground','omit','registration'):
        assert new[key]==base[key],key
    assert new['audit']['complete']==base['audit']['complete']
    assert new['complete']==base['complete']
    assert new['audit']['complete']==(new['complete'] is True)
    info=dict(index=k,design=job['design'],degree=job['degree'],instrument=job['cfg']['instrument'],
              seed=job['cfg']['seed'],offered=len(tr['offers']),attempts=len(tr['tries']),
              complete=new['audit']['complete'],played=False)
    offers=tr['offers']
    tries=tr['tries']
    proofs=[validate_route(job,base,tr,t) for t in offers]
    shift=[Fraction(abs(v['ticks']),v['length']) for v in proofs]
    assert shift==sorted(shift) and tries==offers[:len(tries)] and len(tries)<=2
    tag=new['tag']
    if not tag:
        assert tries==offers[:2]
        for key in ('notes','midi','fingers','assignments','actions','details','audit'):
            assert base[key]==new[key],key
        return info
    assert not tr['hand'] and tries and len(tries)==len(tag['refusals'])+1
    assert base['midi']==tag['reference']!=new['midi'] and base['fingers']!=new['fingers']
    route=tag['route']
    assert all(route[key]==v for key,v in tries[-1].items())
    proof=changed(job,base,new,route,proofs[len(tries)-1])
    source,=[s for s in base['audit']['joins'] if s['slot']==proof['slot']]
    assert source['reserved'] and source['before'] and not source['after'] and source['target_probe']
    return dict(info,played=True,original_fault=source['faulty'],reference=base['midi'],midi=new['midi'],
                assignments=new['fingers'],**proof)


def main():
    checked(HERE.parent/'LOCK.md',LOCK)
    panel,base,pins=baseline.load(REFERENCE)
    partial='--progress' in sys.argv
    if partial:
        rows=json.loads((LOCAL/'progress.json').read_bytes())
    else:
        data=DEST.read_bytes()
        doc=json.loads(data)
        assert doc['pins']==dict(pins,candidate=ARCHIVE,lock=LOCK,run=digest((HERE/'candidate.py').read_bytes()))
        rows=doc['results']
        pins=dict(doc['pins'],candidate_results=digest(data),check=digest(Path(__file__).read_bytes()))
        assert len(rows)==len(base)
    init(NAME)
    results=[]
    for k,r in enumerate(rows):
        try:
            result=check(k,panel[k],base[k],r)
            if result['played']:print(k,result['slot'],result['role'],result['steps'],result['fingers'],result['ticks'])
        except Exception:
            result=dict(index=k,failure=traceback.format_exc())
            print(k,result['failure'])
        results.append(result)
    if not partial:
        raw=encode(dict(pins=pins,results=results))
        (LOCAL/'verified.json').write_bytes(raw)
        print('verified',digest(raw))
    assert not any('failure' in r for r in results)


if __name__=='__main__':main()
