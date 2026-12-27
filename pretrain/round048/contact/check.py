"""Count real changes, retaining cases where a different plan supplied the reference."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,io,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c


def key(r):
    return r['tick'],r['end'],r['pitch'],r['track']


def inspect(p):
    import reader,mr09,keyaudit,substitution15
    from r029 import join29
    from r042 import memory42
    from r024.ledger24 import fingerprint
    midi=reader.verified47(p)
    raw=keyaudit.decode(midi)
    notes,time,q=raw
    rows=p['fingering']['assignments']
    assert q==960 and sorted(map(key,rows))==notes
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert sorted((round(n['on']*q),round(n['end']*q),n['m'],
                   0 if n['bass'] else 2 if n['hand']=='R' else 1) for n in p['actions'])==notes
    targets=join29.sevenths(p,None)
    faults={}
    held={}
    for i,r in targets.items():
        t=round(q*p['structure'][i+1]['t'])
        contacts=[k for k in notes if k[-1]==2 and k[0]<t<k[1] and k[2]%12==r['local_pc']]
        if contacts:held[i]=contacts
        try:join29.complete(p,{i:r},rows)
        except ValueError as err:faults[i]=str(err)
    try:
        result=join29.judge(p,{},None,None)
        assert not (result['pause_ms'] or result['edits'])
        assert result['after']['body']['physical']['rows']==rows
        judge='accepted'
    except ValueError as err:judge=str(err)
    seen=memory42.observations(p,raw)
    fs={key(r):r for r in rows}
    assert len(fs)==len(rows)
    return dict(digest=c.sha(midi),fingers=fingerprint(rows),keys=fs,tempo=time,targets=set(targets),
                faults=faults,holds=held,judge=judge,seen=seen)


def measure(q,b,mode):
    import keyaudit
    ch=q['strokes24']['change']
    i=ch['slot']
    s=q['structure'][i]
    start,stop=[round(x*960) for x in (s['t'],s['t']+s['d'])]
    assert start==ch['cut'] and ch['event']==s['event']
    earlier=sorted(k for k in b['keys'] if k[-1] and k[0]<start<k[1])
    fresh=sorted(k for k in b['keys'] if k[-1] and start<=k[0]<stop)
    assert len(earlier)==int(mode.startswith('held_'))
    assert [i for i,k in enumerate(fresh) if k[-1]==1]==([0] if mode=='redistribute' else [])
    clock=keyaudit.clock(b['tempo'])
    at=lambda t:(clock(t)-clock(start))/960000
    on=[at(k[0]) for k in fresh]
    off=[at(k[1]) for k in fresh]
    pitches=[k[2] for k in fresh]
    source=sorted(n['m'] for n in ch['before'])
    assert all(b-a>=30 for a,b in zip(on,on[1:]))
    assert all(y-x>=60 for x,y in zip(on,off))
    record=dict(event=s['event'],slot=i,start=start,stop=stop,span=round(on[-1]-on[0],3),
                future=ch['future_refingered'],count=len(fresh))
    if earlier:
        assert pitches==(source if mode=='held_up' else source[::-1])
        assert at(earlier[0][1])>on[1]+80 and record['span']>=150
        record['inner']=min(pitches)<earlier[0][2]<max(pitches)
    elif mode=='alternate':
        assert pitches==source+source[::-1]+source
        lifts=[on[j+3]-max(off[j:j+3]) for j in (0,3)]
        assert min(lifts)>=70
        record['lift']=round(min(lifts),3)
    elif mode=='redistribute':
        assert pitches==source and on[1]-on[0]>=95
        record['reach']=source[0]-s['b']
        assert 7<=record['reach']<=12
    else:
        j,=[j for j,m in enumerate(pitches) if m not in source]
        assert pitches[j]%12 not in s['pcs']
        overlap=off[j]-on[j+1]
        if mode=='crush':
            assert len(fresh)==4 and abs(pitches[j]-pitches[j+1])==1 and 30<=overlap<=54
        else:
            assert mode=='passing' and len(fresh)==5 and overlap<0 and off[j-1]<on[j]
            assert pitches[j-1]==pitches[j+2]
            assert all(1<=pitches[h+1]-pitches[h]<=2 for h in (j-1,j))
        record['overlap']=round(overlap,3)
    # The native report rounds endpoint milliseconds before subtracting them.
    assert abs(record['span']-ch['observed']['span_ms'])<=.00101
    return record


def protected(p,motion):
    from r024.voices import voices24
    from r029 import join29
    if not motion:return []
    event,i=motion['event'],motion['slot']
    slots=p['structure']
    assert slots[i]['event']==event
    starts=[s['event'] for s in slots if not s['part'] and not s['local']]
    count=len(p['plans'])
    duties=defaultdict(set)
    if count<len(starts):
        duties['finish'].update(range(starts[count],len(p['bass'])))
    for k in join29.sevenths(p,None):
        duties['retained'].update(slots[j]['event'] for j in (k,k+1))
    for mark in p['cadential']['cadences']:
        duties['cadence'].update(slots[mark[k]]['event'] for k in ('approach','arrival'))
    for mark in p['round024']['details'].get('approaches',[]):
        duties['approach'].update([mark['event']-1,mark['event']])
    for k,l,*_ in p['counterpoint']['required_motion']:
        duties['resolution'].update(slots[j]['event'] for j in (k,l))
    for k,*_ in voices24._obligations(slots):
        duties['obligation'].update(slots[j]['event'] for j in (k,k+1))
    for k in p['round024']['omit']:
        duties['omission'].add(slots[k]['event'])
    return sorted(label for label,d in duties.items() if event in d)


def changes(p,a,q,b,mode):
    log=q['strokes24']
    assert log['mode']==mode and log['sha256']==b['digest']
    same=log['reference']==a['digest']
    played=bool(log['applied'])
    motion=measure(q,b,mode) if played else None
    start,stop=(motion['start'],motion['stop']) if played else (0,0)
    x,y=a['keys'],b['keys']
    def outside(k):return k[3]==0 or not start<=k[0]<stop
    old,new=[{k for k in collection if outside(k)} for collection in (x,y)]
    changed=[k for k in old&new if x[k]!=y[k]]
    prefix=any(k[0]<start for k in (old^new)|set(changed))
    carried=[{k for k in r if k[0]<start<k[1] and k[3]==2} for r in (x,y)]
    carry=carried[0]==carried[1] and all(x[k]==y[k] for k in carried[0])
    score=[name for name in ('bass','structure','cadential','registration','counterpoint')
           if p[name]!=q[name]]
    shape=all(any(v[2]==k[2] and v[1]==k[1] and start<=v[0]<stop and v[3] for v in y)
              for k in x if not outside(k))
    seen=[i for i,(r,s) in enumerate(zip(a['seen'],b['seen'],strict=True)) if r!=s]
    foreign=[i for i in seen if not played or i!=motion['event']]
    memory=p['round024'].get('memory42') or {}
    candidates=[v['event'] for v in memory.get('offers',[]) if v['event']-v['lag'] in seen]
    blocked=protected(p,motion)
    if played and memory.get('status')=='accepted' and motion['event']<=memory['event']:
        blocked.append('accepted_memory')
    good=not (score or changed or old!=new or not carry or not shape or foreign or blocked or
              a['tempo']!=b['tempo'] or b['judge']!='accepted')
    return dict(status=log['status'],motion=motion,same_reference=same,
                exact_control=not played and a['digest']==b['digest'] and a['fingers']==b['fingers'],
                exact_offer=played and same and good,
                unrelated=[len(old-new),len(new-old)],shared_refingered=len(changed),
                changed_prefix=prefix,held_intact=carry,principal_releases_intact=shape,score=score,
                history=seen,foreign_history=foreign,old_cue_changed=candidates,
                dropped_joins=sorted(set(b['faults'])-set(a['faults'])),
                new_faults=b['faults'],lost_hold=sorted(set(a['holds'])-set(b['holds'])),
                changed_hold=sorted(i for i in a['holds'] if a['holds'][i]!=b['holds'].get(i)),
                target_change=a['targets']!=b['targets'],tempo=a['tempo']==b['tempo'],
                judge=b['judge'],midi=b['digest'],fingers=b['fingers'],
                protected=blocked,dropped_memory=bool(memory.get('status')=='accepted' and
                q['round024'].get('memory42')!=memory),
                declines=Counter(z['reason'] for z in log['declines']))


def check(job):
    from r024.strokes import strokes24
    source=c.load(job)
    p=source['base']
    if 'error' in p:return dict(base=p)
    a=inspect(p)
    memory=p['round024'].get('memory42') or {}
    results=dict(midi=a['digest'],joins=len(a['targets']),faults=a['faults'],judge=a['judge'],
                 memory=memory.get('status'),offers=len(memory.get('offers',[])),
                 public={},direct={})
    for name in ('public','direct'):
        for mode,q in source[name].items():
            if 'error' in q:
                results[name][mode]=q
                continue
            b=inspect(q)
            if q['strokes24']['applied']:
                assert c.sha(strokes24.verify(q))==b['digest']
            output=changes(p,a,q,b,mode)
            if name=='direct':
                assert output['same_reference']
                if output['motion']:
                    assert output['motion']['future']==output['shared_refingered']
                    assert not output['changed_prefix'] and output['held_intact']
                    assert not output['foreign_history']
                    assert not any(output['unrelated'])
                else:assert output['exact_control']
            results[name][mode]=output
    return results


def save(path,raw):
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)


def main():
    c.install()
    out={}
    for job in c.jobs():
        item=check(job)
        out[job['id']]=item
        print(job['id'],item.get('judge'),flush=True)
    path=c.LOCAL/'checked.json'
    save(path,json.dumps(out,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode())


if __name__=='__main__':main()
