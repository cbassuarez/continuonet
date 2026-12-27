"""Compare archived R046 plans with R047 public readings, empty transport and take projection."""
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json
spec=spec_from_file_location('read47',Path(__file__).resolve().with_name('replay.py'))
run=module_from_spec(spec)
spec.loader.exec_module(run)


def contact(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def save(file,rows):
    data=(json.dumps(rows,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if file.exists():assert file.read_bytes()==data
    else:file.write_bytes(data)


def check(old,p,empty,history,expected_take):
    import reader,keyaudit,substitution15,mr09,record,assess8
    from round024.takes import reading
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r030 import measured30
    from r031 import commit31
    from r042 import memory42
    prior=old['round024']
    baseline=reader.verified46(old)
    assert prior['model']=='R046'
    tr=p['round024']
    et=empty['round024']
    assert tr['model']==et['model']=='R047'
    for q in p,empty:
        assert reader.verified47(q)==baseline
        for k in old.keys()-{'round024'}:
            assert old[k]==q[k],k
        trace=q['round024']
        for k in prior.keys()-{'model','evidence'}:
            assert trace[k]==prior[k],k
    assert 'join29' not in tr
    assert set(et)==set(tr)|{'join29'} and set(tr)==set(prior)
    notes,tempo,ppq=decoded=keyaudit.decode(baseline)
    rows=p['fingering']['assignments']
    assert notes==sorted(map(contact,rows)) and ppq==960
    assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,rows)
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    required=join29.sevenths(p,None)
    join29.complete(p,required,rows)
    ledger=reader.performance(p)
    assert ledger['midi']==run.sha(baseline)
    phys=ledger['summary']['physical']
    assert not phys['unresolved_exact'] and not phys['missing']
    assert len(ledger['contacts'])==len(notes)
    seen=memory42.observations(p,decoded)
    assert seen==memory42.observations(old,decoded)==measured30.remember(empty)
    if history is not None:assert history==seen
    # The full emitted clock and all physical segments are observable in an empty handoff.
    hand=et['join29']
    token=hand['after']
    body=token['body']
    assert token['digest']==fingerprint(body)
    assert body['starts']==[0] and body['closed'] and not body['owed'] and body['stages']==1
    assert hand['source']==tr['sha256'] and not hand['edits'] and not hand['pause_ms']
    assert body['physical']['rows']==rows
    assert list(map(tuple,body['physical']['tempo']))==list(map(tuple,tempo))
    assert measured30.checked(body)==seen[-measured30.WINDOW:]
    commit31.check(tr.get('pince'),body['physical']['rows'])
    # Project the exact registered seconds independently of the handoff and reconstruct MIDI.
    take=reading(p)
    if expected_take is not None:
        assert take=={k:v for k,v in expected_take.items() if k!='rounds'}
    def projection(piece):return take['notes']
    projected=join29.judge(p,{},None,projection)
    assert not projected['edits'] and not projected['pause_ms']
    retained=projected['after']
    assert retained['digest']==fingerprint(retained['body'])
    rendered=retained['body']['physical']
    assert rendered['cut']==body['physical']['cut']
    assert rendered['tempo']==body['physical']['tempo']
    assert sorted(rendered['rows'],key=contact)==sorted(rows,key=contact)
    sink=assess8.MemoryFile()
    record.midi(p,sink,record.clock(p)[0],[(m,a,b,h) for a,b,m,h in map(contact,rendered['rows'])])
    assert sink.data==baseline
    return seen,dict(midi=tr['sha256'],hands=fingerprint(rows),history=fingerprint(seen),
                     take=fingerprint(take),evidence=tr['evidence'],body=token['digest'],
                     targets=len(required),contacts=len(notes),events=len(seen))


def isolate(base,asked,e):
    p=base['round024']
    q=asked['round024']
    log=q['pince']
    assert log['reference']==p['sha256'] and log['requested']==e
    assert p.get('memory42')==q.get('memory42')
    for name in ('registration','bass','structure','voicelines','counterpoint','cadential','trajectory'):
        assert base[name]==asked[name],name
    x=list(base['fingering']['assignments'])
    y=list(asked['fingering']['assignments'])
    row,=log['decisions']
    if log['status']=='declined':
        assert x==y and p['sha256']==q['sha256'] and base['actions']==asked['actions']
        return row['reason']
    assert log['status']=='explicit' and log['event']==e
    a,b,c=row['notes']
    assert a[2]==c[2] and a[2]-b[2] in (1,2)
    assert a[0]<a[1]<b[0]<b[1]<c[0]<c[1]
    principal,=[v for v in x if contact(v)==(a[0],c[1],a[2],0)]
    x.remove(principal)
    for (start,end,key),track,digit in zip((a,b,c),(0,1,1),log['fingers'],strict=True):
        n,=[v for v in y if contact(v)==(start,end,key,track)]
        assert n['hand']=='L' and n['finger']==digit
        y.remove(n)
    assert x==y and log['fingers'][0]==log['fingers'][2]==principal['finger']
    return 'isolated'


def main():
    run.install()
    details=json.loads((run.OLD/'details.json').read_bytes())
    index={r['id']:r for r in details}
    takes={r['id']:r for name in ['pairs','planned'] for r in json.loads((run.OLD/(name+'.json')).read_bytes())}
    assert len(index)==67 and len(takes)==66
    records={}
    roles=Counter()
    statuses=Counter()
    contrasts=Counter()
    for path in run.files():
        prev=run.load(path)
        actual=run.load(run.OUT/'whole'/path.name)
        stream=run.load(run.OUT/'empty'/path.name)
        name=path.name.split('.')[0]
        assert set(actual)==set(stream)=={None,*prev['sites']}
        assert prev['cfg'].get('pince') is None
        plain=actual[None]
        history,res=check(prev['ordinary'],plain,stream[None],None,None)
        records[name]=res
        for e,role in prev['sites'].items():
            label=name+'-'+str(e)
            old=index[label]
            assert old['ordinary']==res['midi'] and role==old['role']
            prior=prev['planned'][e]
            q=actual[e]
            sample=takes.get(label)
            if sample:
                assert sample['plain']['config']==prev['cfg']
                assert sample['turn']['config']==dict(prev['cfg'],pince=dict(event=e))
                assert sample['turn']['take']['rounds']==prev['cfg']['passes']
                from round024.takes import reading
                assert sample['plain']['take']==dict(reading(plain),rounds=prev['cfg']['passes'])
            _,row=check(prior,q,stream[e],history,sample['turn']['take'] if sample else None)
            status=isolate(plain,q,e)
            assert row['midi']==old['planned']['sha']
            assert (status=='isolated')==old['planned']['isolated']==bool(sample)
            assert old['planned']['reason']==(None if sample else status)
            assert row['targets']==old['targets']
            prior_status=('isolated' if old['actual']['isolated'] else
                          'declined' if old['actual']['status']=='declined' else
                          'other keys changed' if 'other_keys' in old['actual']['changed']
                          else 'fingers changed')
            contrasts[(prior_status+' to '+status)]+=1
            row['result']=status
            records[label]=row
            statuses[status]+=1
            roles[role]+=1
        print(name,len(prev['sites']),flush=True)
    old={k:v for k,v in records.items() if 'result' not in v}
    requests={k:v for k,v in records.items() if 'result' in v}
    assert len(old)==39 and set(requests)==set(index)
    save(run.OUT/'fingerprints.json',records)
    run.frozen()
    result=dict(player=run.PLAYER.name,archive=run.ARCHIVE,contact_archive=run.FROZEN,
        ordinary=len(old),requests=len(requests),whole_and_empty=len(records),results=statuses,roles=roles,
        versus_old_public=contrasts,
        contacts=sum(row['contacts'] for row in records.values()),
        observations=sum(row['events'] for row in records.values()),matched_takes=len(takes),
        ordinary_joins=sum(v['targets'] for v in old.values()),
        requested_joins=sum(v['targets'] for v in requests.values()),
        declined=[k for k,r in requests.items() if r['result']!='isolated'],
        fingerprints=run.sha((run.OUT/'fingerprints.json').read_bytes()))
    save(run.HERE/'checks.json',result)
    print(result)


if __name__=='__main__':main()
