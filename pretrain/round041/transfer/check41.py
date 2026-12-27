"""Repeat R040 checks using the literal minimum clocks. Measure the memory write."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import gzip
import json
import sys
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run41 import HERE,ROOT,DATA,inputs,init
from capture import BASIC,inspect,digest,encode
from check40 import UNIT,times,press,millis,keyboard,changed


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
    settles=max(probe+1,joint+((150*UNIT+rate-1)//rate))
    support_end=min(held[0][1],bass[1],times(support)[1])
    latest=min(b-((100*UNIT+rate-1)//rate),support_end-1)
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
    settle=(notes[0][1]-joint)*rate
    final=(b-notes[-1][0])*rate
    assert settle>=150*UNIT and final>=100*UNIT
    return dict(settling_numerator=settle,return_numerator=final,denominator_per_ms=UNIT,
                slot=i,role=role,rank=rank,source_rank=earlier,pitch=home,source_pitch=previous,
                octave=(home-previous)//12,source_kinds=sorted(set(kinds)),steps=steps,
                ticks=delta,shift_ms=round(delta*rate/UNIT,3),length=stop-start,strokes=len(notes),
                settled_ms=round(settle/UNIT,9),final_ms=round(final/UNIT,9),
                exact_internal=delta==0,exact_outer=(part[0][1],part[-1][2])==(a,b),
                phase=next(v['kind'] for v in base['audit']['joins'] if v['slot']==i),
                held=held[0],host=press(host),support=press(support),start=start)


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


def observe(p,proof):
    """Classify the adjacent excursion from actual pitches in the changed voice."""
    tag=p['tag']['route']
    heard=p['hearing']
    line=heard['line']
    previous=line['heard41']['earlier']
    lane,=[j for j,seq in enumerate(line['strikes']) if len(seq)>1]
    assert sorted(map(len,line['strikes']))[:2]==[0,1]
    assert lane==proof['rank'] and lane==tag['rank']
    assert heard['voice']==[['v'+str(lane)]]*proof['strokes']
    path=line['strikes'][lane]
    assert path==[[m,x,y] for x,y,m in tag['notes']]
    keys=[m for m,x,y in path]
    assert keys[0]==keys[-1] and len(set(keys)) in (2,3)
    steps=[0]
    for m,n in zip(keys,keys[1:]):
        assert abs(m-n) in (1,2)
        steps.append(steps[-1]+(1 if n>m else -1))
    assert steps==tag['steps']
    if len(set(keys))==2:
        if len(path)>3:kind,family='trill',1
        else:kind,family=('upper' if keys[1]>keys[0] else 'lower'),2
    else:
        kind,family=('turn' if min(keys)<keys[0]<max(keys) else 'line'),3
    assert line['heard41']==dict(earlier=previous,rank=lane,family=family,shape=kind,steps=steps)
    current={k:line['heard20'][k] for k in ('activity','family','voice')}
    assert current==dict(voice=lane,activity=2,family=family)
    stored=heard['history']
    assert stored['slot']==proof['slot'] and stored['rank']==lane
    assert stored['sign']==stored['stored']==family
    assert stored['strikes']==line['strikes']
    earlier13=line.get('heard13',[])
    if earlier13:
        assert any(row['rank']==lane and row['keys']==keys for row in earlier13)
    return dict(rank=lane,keys=keys,steps=steps,shape=kind,family=family,earlier=previous,
                current=current,inflection=[v['shape'] for v in earlier13],history_event=stored['event'],
                written_voice=stored['rank'],written_family=stored['stored'],
                corrected_rank=previous['voice']!=lane,corrected_family=previous['family']!=family)


def compare40(prev,new,result):
    same=prev['midi']==new['midi']
    fingers=prev['fingers']==new['fingers']
    for k in ('score','clock','registration','structure','omit','ground','initial'):
        assert prev[k]==new[k],k
    for a,b in zip(prev['audit']['joins'],new['audit']['joins'],strict=True):
        for k in ('slot','kind','held','mode','issues','approach_probe','target_probe'):
            assert a[k]==b[k],k
    if not result['played'] and not prev['tag']:
        assert same and fingers and prev['actions']==new['actions']
        return dict(same_midi=True,same_fingers=True)
    if not prev['tag'] or not result['played']:
        return dict(same_midi=same,same_fingers=fingers,selection_changed=True)
    old=prev['tag']['route']
    now=new['tag']['route']
    for k in ('slot','role','rank','source_rank','original','steps','previous','fingers'):
        assert old[k]==now[k],k
    i=now['slot']
    shift=now['shift']-old['shift']
    for j,((x,y,m),(a,b,n)) in enumerate(zip(old['notes'],now['notes'],strict=True)):
        assert m==n and a-x==(shift if j else 0)
        assert b-y==(shift if j+1<len(now['notes']) else 0)
    future=lambda p:[n for n in p['actions'] if n['i']>i and n['hand']=='R']
    drift=[]
    before,after=keyboard(prev),keyboard(new)
    for a,b in zip(future(prev),future(new),strict=True):
        assert dict(a,on=b['on'],end=b['end'])==b
        f,g=before[press(a)],after[press(b)]
        assert f['finger']==g['finger'] and f.get('transfer')==g.get('transfer')
        if a==b:continue
        drift.append(max(abs(millis(new['clock'],x)-millis(new['clock'],y)) for x,y in zip(times(a),times(b))))
    return dict(same_midi=same,same_fingers=fingers,selection_changed=False,shift_delta_ticks=shift,
               previous_shift=old['shift'],retimed=len(drift),later_max_ms=round(max(drift,default=0),6))


def verify(k,job,base,old,new):
    assert new['model']=='R041'
    result=check(k,job,base,new)
    for a,b in zip(base['audit']['joins'],new['audit']['joins'],strict=True):
        for key in ('slot','issues','approach_probe','target_probe','mode','held'):
            assert a[key]==b[key],key
    if result['played']:
        assert result['later_fingers']==result['later_transfers']==0
        result['heard']=observe(new,result)
        result['notes']=new['tag']['route']['notes']
    result['r040']=compare40(old,new,result)
    return result


def main():
    player=Path(sys.argv[1]).resolve()
    panel,base,prior,pins=inputs(player)
    partial='--progress' in sys.argv
    if partial:
        rows=json.loads((DATA/'progress.json').read_bytes())
    else:
        blob=(DATA/(player.name+'.json')).read_bytes()
        doc=json.loads(blob)
        rows=doc['results']
        assert doc['pins']==pins and len(rows)==128
        pins.update(received=digest(blob),audit=digest(Path(__file__).read_bytes()))
    init(str(player.relative_to(ROOT/'local')))
    results=[]
    timing_hashes=[]
    clock_folder=ROOT/'local/round040/clock'
    for k,r in enumerate(rows):
        try:
            result=verify(k,panel[k],base[k],prior[k],r)
            raw_control=gzip.decompress((clock_folder/f'transfer-{k:03d}.json.gz').read_bytes())
            timing_hashes.append(digest(raw_control))
            control=json.loads(raw_control)
            assert control['index']==k and control['model']=='R040'
            result['timing_only']=compare40(control,r,result)
            result['timing_only']['same_actions']=control['actions']==r['actions']
            result['timing_only']['same_offers']=control['return_trace']['offers']==r['return_trace']['offers']
            result['timing_only']['same_route']=control['tag']==r['tag']
            if result['played']:print(k,result['settled_ms'],result['final_ms'],result['heard'],result['r040'])
        except Exception:
            result=dict(index=k,failure=traceback.format_exc())
            print(k,result['failure'])
        results.append(result)
    assert all('failure' not in r for r in results)
    if partial:return
    pins['clock_sha256_list']=digest(encode(timing_hashes))
    changes=[r for r in results if r['played']]
    observed=[r for r in results if r.get('r040',{}).get('shift_delta_ticks')]
    total=dict(requests=len(results),designs=len({r['design'] for r in results}),
               played=len(changes),extra=sum(r['added'] for r in changes),
               unchanged_r039=len(results)-len(changes),
               timing_only_same_midi=sum(r['timing_only']['same_midi'] for r in results),
               timing_only_same_fingers=sum(r['timing_only']['same_fingers'] for r in results),
               timing_only_same_actions=sum(r['timing_only']['same_actions'] for r in results),
               timing_only_same_offers=sum(r['timing_only']['same_offers'] for r in results),
               timing_only_same_route=sum(r['timing_only']['same_route'] for r in results),
               same_midi_r040=sum(r['r040']['same_midi'] for r in results),
               same_fingers_r040=sum(r['r040']['same_fingers'] for r in results),
               complete=sum(r['complete'] for r in results),
               complete_joins=sum(not s['issues'] for r in rows for s in r['audit']['joins']),
               written_joins=sum(len(r['audit']['joins']) for r in rows),
               corrected_rank=sum(r['heard']['corrected_rank'] for r in changes),
               corrected_family=sum(r['heard']['corrected_family'] for r in changes),
               labels=Counter(r['heard']['shape'] for r in changes),
               shift_delta=[r['index'] for r in observed],
               retimed_vs_r039=sum(r['retimed'] for r in changes),
               max_later_vs_r039_ms=max((r['later_ms'] for r in changes),default=0),
               retimed_vs_r040=sum(r['r040'].get('retimed',0) for r in changes),
               max_later_vs_r040_ms=max((r['r040'].get('later_max_ms',0) for r in changes),default=0),
               previous_selection_changed=[r['index'] for r in results if r['r040'].get('selection_changed')])
    detail=encode(results)
    (DATA/'verified.json').write_bytes(detail)
    out=dict(pins=dict(pins,checked=digest(detail)),overall=total,changed=changes,
             incomplete=[r['index'] for r in results if not r['complete']])
    (HERE/'results.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    print(total)


if __name__=='__main__':main()
