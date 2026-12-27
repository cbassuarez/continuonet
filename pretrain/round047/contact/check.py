"""Check arm attribution, deduplication and exact note indices on saved R046 pairs."""
from pathlib import Path
from collections import Counter
import csv,io,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c


def save(name,raw):
    path=c.HERE/name
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)


def read(stem):
    return json.loads((c.OUT/(stem+'.json')).read_bytes())


def validate(index):
    samples=set()
    seen=set()
    for name,arm in [('pairs','actual'),('planned','planned')]:
        for row in read(name):
            r=index[row['id']]
            assert r[arm]['isolated'] and row['id'] not in seen
            assert (name=='pairs')==r['actual']['isolated']
            seen.add(row['id'])
            a,b=row['plain'],row['turn']
            e=row['event']
            assert b['config']==dict(a['config'],pince={'event':e})
            assert e==r['event'] and row['role']==r['role']
            plain,turn=[item['take'] for item in (a,b)]
            assert all(plain[k]==turn[k] for k in ('bass','length','rounds'))
            x,y=plain['notes'],turn['notes']
            digest=c.sha(json.dumps([x,y],separators=(',',':')).encode())
            assert digest not in samples
            samples.add(digest)
            i,=row['plain_left']
            j,k,l=row['turn_left']
            m,n=row['next']
            assert x[m]==y[n] and x[m][1]==plain['bass'][e+1]
            assert x[i][0]==y[j][0]==y[l][0] and x[i][0]-y[k][0] in (1,2)
            assert plain['bass'][e]==x[i][1]==y[j][1]<y[j][2]<=y[k][1]<y[k][2]<=y[l][1]<y[l][2]==x[i][2]
            assert sorted(x[:i]+x[i+1:])==sorted(q for h,q in enumerate(y) if h not in (j,k,l))
    assert seen=={k for k,r in index.items() if r['planned']['isolated']}
    return len(samples)


def counts(selected,arm):
    cases=[r[arm] for r in selected]
    return dict(requests=len(cases),statuses=Counter(q['status'] for q in cases),
        exact=sum(q['isolated'] for q in cases),changed=Counter(k for q in cases for k in q['changed']),
        reasons=Counter(q['reason'] for q in cases if q['reason']),
        failed_jobs=sum(bool(q['lost_joins']) for q in cases),
        lost_joins=sum(len(q['lost_joins']) for q in cases),
        lost_ties=sum(len(q['lost_ties']) for q in cases),
        distinct_joins=len({(r['ordinary'],i) for r in selected for i in r[arm]['lost_joins']}),
        distinct_ties=len({(r['ordinary'],i) for r in selected for i in r[arm]['lost_ties']}))


def report():
    rows=read('details')
    index={r['id']:r for r in rows}
    assert len(index)==67 and all(r['ordinary_judge']=='accepted' for r in rows)
    unique=validate(index)
    stats=dict(archive=c.ARCHIVE,requests=len(rows),jobs=len({r['ordinary'] for r in rows}),
               checked_joins=sum(r['targets'] for r in rows),
               distinct_joins=sum({r['ordinary']:r['targets'] for r in rows}.values()),
               paired_schedules=unique,actual=counts(rows,'actual'),planned=counts(rows,'planned'),
               actual_declines=counts([r for r in rows if r['actual']['status']=='declined'],'actual'),
               same_turn_midi=sum(r['actual']['sha']==r['planned']['sha'] for r in rows),
               details_sha=c.sha((c.OUT/'details.json').read_bytes()))
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(('case','role','explicit','planned','same_MIDI','other_removed','other_added',
        'shared_row_changes','lost_root_holds','failed_joins','new_join_faults','changes'))
    for r in rows:
        a,b=r['actual'],r['planned']
        def label(row):
            return row['reason'] or ('isolated' if row['isolated'] else 'other changes')
        w.writerow([r['id'],r['role'],label(a),label(b),int(a['sha']==b['sha']),*a['edits'],
            a['differing_shared_fingers'],' '.join(map(str,a['lost_ties'])),
            ' '.join(map(str,a['lost_joins'])), ' | '.join(
            f"{j} {a['faults'][str(j)][0]}" for j in a['lost_joins']),' '.join(a['changed'])])
    save('sites.csv',out.getvalue().encode())
    save('counts.json',(json.dumps(stats,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(stats))


if __name__=='__main__':report()
