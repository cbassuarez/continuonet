"""Check exact restoration, donor timing and the limits of every change from R044."""
from pathlib import Path
from collections import Counter
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from donor45 import allreads,changed,PLAYER,SEAL
from read45 import HERE,DATA,jobs,encode,fp,sha
from measure import audit,compare,BASIC


def touch(r):
    return (r['tick'],r['end'],r['pitch'])


def changes(record,ignores):
    return sorted(encode(n) for n in record['rows'] if n['track']!=2 or touch(n) not in ignores)


def other_actions(record,ignores):
    return [x for x in record['actions'] if tuple(x[1:4]) not in ignores]


def one(idx,c,d,old,new,donor):
    v=new['new']['turn45']
    j=v['slot']
    rank=v['rank']
    src=v['source_rank']
    role=v['role']
    start=v['position']
    trace=donor['draft']
    assert v['reference']==old['midi'] and v['draft']==trace['midi']
    assert j-1 in d['approaches'] and role in (3,5)
    assert all(old[k]==new[k] for k in ('structure','registration','cadences','tempo',
                                         'complete','recognized','by_join','parallels','unprepared'))
    assert new['complete'] is True and all(x is True for x in new['by_join'].values())
    assert all(x==y for i,(x,y) in enumerate(zip(old['lines'],new['lines'],strict=True)) if i!=j)
    assert new['lines'][j]['type']=='turn45'
    a,b=new['structure'][j-1:j+1]
    original=trace['lines'][j]['strikes'][src]
    assert len(original)==v['count']
    motif=original[start:start+3]
    assert motif==v['original'] and len(motif)==3
    notes=v['notes']
    home=b['voicing'][rank]
    assert motif[0][0]==trace['structure'][j]['voicing'][src]
    assert motif[0][0]==motif[2][0] and 1<=abs(motif[1][0]-motif[0][0])<=2
    assert b['degrees'][str(role)]==home%12==motif[0][0]%12
    assert trace['structure'][j]['degrees'][str(role)]==home%12
    assert all(k[2]-m[0]==v['octave'] for m,k in zip(motif,notes,strict=True))
    assert notes[0][2]==notes[2][2]==home and notes[1][2]%12 not in b['pcs']
    for m,t,u in motif:
        assert sum(r['track']==2 and touch(r)==(t,u,m) for r in trace['rows'])==1
    assert any(i==j and [m,a,z] in motif and kind not in BASIC for i,a,z,m,kind in trace['actions'])
    expected=[[m,t,u] for t,u,m in notes]
    assert new['lines'][j]['strikes'][rank]==expected
    assert all(a<b<=t<z for (a,b,m),(t,z,n) in zip(notes,notes[1:]))
    offset=v['shift']
    assert all(notes[k][1]-motif[k][2]==offset for k in (0,1))
    assert all(notes[k][0]-motif[k][1]==offset for k in (1,2))
    assert 4*abs(offset)<=round(b['d']*960)
    for lo,hi,new_lo,new_hi in ((motif[0][2],motif[1][1],notes[0][1],notes[1][0]),
                            (motif[1][1],motif[1][2],notes[1][0],notes[1][1]),
                            (motif[1][2],motif[2][1],notes[1][1],notes[2][0])):
        assert audit.length(trace['tempo'],lo,hi)==audit.length(new['tempo'],new_lo,new_hi)
    host=(notes[0][0],notes[2][1],home)
    first,=[r for r in old['rows'] if r['track']==2 and touch(r)==host]
    assert first['finger']==v['previous'] and 'transfer' not in first
    new_keys={tuple(x) for x in notes}
    assert changes(old,{host})==changes(new,new_keys)
    assert other_actions(old,{host})==other_actions(new,new_keys)
    selected=sorted([r for r in new['rows'] if r['track']==2 and touch(r) in new_keys],key=touch)
    assert [list(touch(n)) for n in selected]==notes
    fingers=[n['finger'] for n in selected]
    assert fingers==v['fingers'] and all('transfer' not in r for r in selected)
    assert all((r['finger']-s['finger'])*(r['pitch']-s['pitch'])>0 for r,s in zip(selected,selected[1:]))
    width=round(b['d']*960)
    tick=round(b['t']*960)
    assert tick<=host[0]<host[1]<=tick+width
    other,=[r for r in old['rows'] if r['track']==2 and tick<=r['tick']<tick+width and touch(r)!=host]
    first_duration=audit.length(new['tempo'],max(host[0],other['tick']),notes[0][1])
    final_duration=audit.length(new['tempo'],notes[2][0],notes[2][1])
    assert first_duration>=150 and final_duration>=100
    prior=audit.join(c,d,old,j-1)
    result=audit.join(c,d,new,j-1)
    assert prior['ok'] and result['ok'] and prior['held']==result['held']
    return dict(index=idx,design=c['design'],degree=c['degree'],slot=j,origin=donor['origin'],
                keyboard=c['cfg']['instrument'],seed=c['cfg']['seed'],role=role,source_rank=src,rank=rank,
                cycle=j//d['width']+1,terminal=j==d['positions']-1,turn_length=len(original),
                position=start,donor=motif,actual=notes,octave=v['octave'],shift=offset,
                auxiliary_same_ticks=notes[1][1]-notes[1][0]==motif[1][2]-motif[1][1],
                donor_aux_ms=audit.length(trace['tempo'],motif[1][1],motif[1][2]),
                emitted_aux_ms=audit.length(new['tempo'],notes[1][0],notes[1][1]),
                anchors_ms=[first_duration,final_duration],before=host,
                old_finger=first['finger'],fingers=fingers,outgoing_changed=fingers[-1]!=first['finger'],
                adjacent=v['adjacent'],choice=v['choice'],held=result['held'],
                overlap_ms=[prior['overlap'],result['overlap']],
                source=v['draft'],reference=v['reference'],played=new['midi'])


def main():
    old,prior,current,pins=allreads()
    panel=jobs()
    raw=(DATA/'donors.json').read_bytes()
    doc=json.loads(raw)
    assert tuple(doc['captures'])==pins and doc['driver']==sha((HERE/'donor45.py').read_bytes())
    cases=list(changed(old,prior,current))
    assert sorted(map(int,doc['records']))==cases
    for i,(x,y) in enumerate(zip(prior,current,strict=True)):
        assert x['status']==y['status']=='played'
        if i not in cases:
            assert compare.same_schedule(x,y)
            assert x['actions']==y['actions'] and x['lines']==y['lines']
    differences=[]
    for i in cases:
        k,cfg,design=panel[i]
        differences.append(one(k,cfg,design,prior[k],current[k],doc['records'][str(k)]))
    detail=dict(archive=SEAL,captures=pins,observations=sha(raw),observer=doc['driver'],
                analysis=sha(Path(__file__).read_bytes()),unchanged=len(panel)-len(cases),indices=cases,
                origins=Counter(x['origin'] for x in differences),details=differences)
    (HERE/'donor-evidence.json').write_text(json.dumps(detail,indent=1)+'\n')
    for r in differences:print(r['index'],r['role'],r['source_rank'],r['rank'],r['turn_length'],r['position'],
        r['octave'],r['shift'],r['fingers'],r['adjacent'],r['choice'],r['anchors_ms'],
        r['donor_aux_ms'],r['emitted_aux_ms'],r['overlap_ms'])


if __name__=='__main__':main()
