"""Read only the captured local synthetic performances and report matched contacts."""
from collections import Counter
from pathlib import Path
import gzip,json,pickle,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c


def ticket(q):
    return q['round024']['sha256']


def inspect(p):
    import reader,keyaudit,substitution15
    from r029 import join29
    from r031 import commit31
    digest=reader.verified46(p)
    notes,tempo,ppq=keyaudit.decode(digest)
    assert ppq==960 and notes==sorted((round(a['on']*960),round(a['end']*960),a['m'],
                 0 if a['bass'] else 2 if a['hand']=='R' else 1) for a in p['actions'])
    rows=p['fingering']['assignments']
    assert substitution15.verify(notes,tempo,ppq,rows) and keyaudit.scan(notes,tempo,ppq)['passed']
    assert notes==sorted(key(r) for r in rows)
    commit31.check(p['round024'].get('pince'),rows)
    faults={}
    holds=set()
    targets=join29.sevenths(p,None)
    for i,role in targets.items():
        slots=p['structure']
        pos=round(960*slots[i+1]['t'])
        root=role['local_pc']
        if any(h==2 and a<pos<b and m%12==root for a,b,m,h in notes):holds.add(i)
        try:join29.complete(p,{i:role},rows)
        except ValueError as err:faults[i]=[str(err),role.get('faults',[])]
    try:
        verdict=join29.judge(p,{},None,None)
        assert verdict['pause_ms']==verdict['edits']==0
        assert verdict['after']['body']['physical']['rows']==rows
        judge='accepted'
    except ValueError as err:judge=str(err)
    return dict(notes=notes,tempo=tempo,rows={key(r):r for r in rows},
                faults=faults,holds=holds,judge=judge,targets=set(targets))


def key(r):
    return (r['tick'],r['end'],r['pitch'],r['track'])


def indices(p,e):
    return sorted([i for i,a in enumerate(p['actions']) if a['event']==e and a['hand']=='L'],
                  key=lambda i:p['actions'][i]['on'])


def compare(p,q,a,b,e,role):
    if 'refusal' in q:return dict(status='refused',reason=q['refusal'],isolated=False)
    log=q['round024']['pince']
    candidate,=log['decisions']
    assert candidate['event']==log['requested']==e
    explicit=log['status']=='explicit'
    start=round(960*p['bass'][e][1])
    left=indices(q,e)
    signal=len(left)==3
    assert signal==explicit
    old=set(a['notes'])
    new=set(b['notes'])
    before=a['rows'].copy()
    after=b['rows'].copy()
    anchor=True
    if explicit:
        assert log['event']==e
        x,y,z=candidate['notes']
        assert x[2]==z[2]==p['bass'][e][0] and x[2]-y[2] in (1,2)
        assert start==x[0]<x[1]<=y[0]<y[1]<=z[0]<z[1]
        orig,=[k for k in old if k[0]==start and k[3]==0]
        transformed=[(*x,0),(*y,1),(*z,1)]
        anchor=(orig==(x[0],z[1],x[2],0) and
                log['fingers'][0]==log['fingers'][2]==before[orig]['finger'] and
                dict(before[orig],end=x[1])==after[transformed[0]])
        old.remove(orig)
        del before[orig]
        for k in transformed:
            new.remove(k)
            del after[k]
    changed=[k for k in ('registration','bass','seed','structure','key','instrument','meter',
                       'counterpoint','cadential','voicelines') if p.get(k)!=q.get(k)]
    if a['tempo']!=b['tempo']:changed.append('tempo')
    if not anchor:changed.append('principal')
    if old!=new:changed.append('other_keys')
    if before!=after:changed.append('other_fingers')
    assert a['targets']==b['targets']
    fail=set(b['faults'])-set(a['faults'])
    lost=a['holds']-b['holds']
    return dict(status=log['status'],reference_matches=log['reference']==ticket(p),signal=signal,
                reason=candidate.get('reason'),sha=ticket(q),changed=changed,
                edits=[len(old-new),len(new-old)],
                differing_shared_fingers=sum(before[k]!=after[k] for k in old&new),
                lost_joins=sorted(fail),lost_ties=sorted(lost),faults=b['faults'],
                judge=b['judge'],isolated=explicit and not changed and not fail and not lost
                and b['judge']=='accepted' and a['judge']=='accepted')


def sample(job,p,q,e,role):
    from round024.takes import reading
    cfg=job['cfg']
    def take(piece,options):
        return dict(config=options,take=dict(reading(piece),rounds=cfg['passes']))
    plain=take(p,cfg)
    turn=take(q,dict(cfg,pince={'event':e}))
    one,three=indices(p,e),indices(q,e)
    assert len(one)==1 and len(three)==3
    def next_bass(piece):
        i,=[i for i,a in enumerate(piece['actions']) if a['event']==e+1 and a['bass']]
        return i
    nxt=[next_bass(r) for r in (p,q)]
    def remainder(row,indices):
        return sorted(n for i,n in enumerate(row['take']['notes']) if i not in indices)
    assert remainder(plain,one)==remainder(turn,three)
    assert plain['take']['notes'][nxt[0]]==turn['take']['notes'][nxt[1]]
    line=[s['b'] for s in p['structure'] if s['cycle']==0]
    return dict(id=c.key(job)+'-'+str(e),panel=job['panel'],index=job['index'],event=e,role=role,
                shape=[(m-line[0])%12 for m in line],plain=plain,turn=turn,
                plain_left=one,turn_left=three,next=nxt)


def captured(job):
    path=c.OUT/(c.key(job)+'.pkl.gz')
    data=path.read_bytes()
    assert c.sha(data)==path.with_suffix('.sha').read_text()
    row=pickle.loads(gzip.decompress(data))
    assert all(row[k]==v for k,v in job.items())
    return row


def dump(path,data):
    out=json.dumps(data,sort_keys=True,default=lambda x:x.item(),allow_nan=False,separators=(',',':')).encode()
    if path.exists():assert path.read_bytes()==out
    else:path.write_bytes(out)


def main():
    c.install()
    actual,planned,seen=[],[],set()
    rows=[]
    for job in c.jobs():
        item=captured(job)
        p=item['ordinary']
        assert 'refusal' not in p
        a=inspect(p)
        for e,role in job['sites'].items():
            row=dict(id=c.key(job)+'-'+str(e),event=e,role=role,ordinary=ticket(p),
                     ordinary_judge=a['judge'],ordinary_faults=a['faults'],targets=len(a['targets']))
            for arm,output in [('actual',actual),('planned',planned)]:
                q=item[arm][e]
                b=inspect(q) if 'refusal' not in q else None
                r=row[arm]=compare(p,q,a,b,e,role)
                if r['isolated']:
                    key=(ticket(p),ticket(q))
                    if key not in seen:
                        output.append(sample(job,p,q,e,role))
                        seen.add(key)
            rows.append(row)
    assert len(rows)==67
    dump(c.OUT/'pairs.json',actual)
    dump(c.OUT/'planned.json',planned)
    dump(c.OUT/'details.json',rows)
    print(len(actual),len(planned))
    for arm in ('actual','planned'):
        print(arm,Counter((r[arm]['status'],r[arm]['isolated'],r[arm].get('reason')) for r in rows))
        print('failed joins',sum(len(r[arm].get('lost_joins',())) for r in rows))
        print('ties',sum(len(r[arm].get('lost_ties',())) for r in rows))


if __name__=='__main__':main()
