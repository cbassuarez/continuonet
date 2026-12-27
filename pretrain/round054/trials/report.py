"""Read only retained contacts for comparisons. Retain preview MIDI separately."""
from collections import Counter
from pathlib import Path
import csv,sys,gzip,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run54 import HERE,OUT,PRE,sha,encode,fp,keys,PIN,locked
sys.path.insert(0,str(PRE/'round043/transfer'))
import audit

def joins(job,row):
    w=job['width']
    slots=[w*i-2 for i in range(1,job['jobs'][row['route']]['passes']+1)] if job['seventh'] else []
    assert set(map(int,row['joins']))<=set(slots)
    source=dict(structure=row['structure'],by_join=row['joins'],**row['physical'])
    return [audit.join(dict(degree='V'),dict(root=row['structure'][i]['degrees']['7'],approaches=slots),source,i)
            for i in slots]

def validated_spread(r,base):
    # The sealed player permits locked upper resolutions and keys carried over
    # the boundary. Audit the actual free notes instead of assuming three new attacks.
    x=r['lines'][-1]['ending54']
    start=r['slots'][-1]['a']
    grip=set(r['structure'][-1]['voicing'])
    def upper(z):return [(t,u,m) for t,u,m,h in keys(z['physical']['rows']) if h==2]
    old=sorted((t,u,m) for t,u,m in upper(base) if t>=start)
    new=sorted((t,u,m) for t,u,m in upper(r) if t>=start)
    carried=sorted(m for t,u,m in upper(r) if t<start<u)
    assert set(x['pitches'])|set(carried)==grip and set(x['pitches']).isdisjoint(carried)
    assert sorted(carried)==sorted(x['carried'])
    assert sorted((m,u) for t,u,m in old)==sorted((m,u) for t,u,m in new)
    assert old[0][0]==new[0][0] and len(old)==len(new)==len(x['times'])
    locked=set(x['locked'])
    assert [(t,u,m) for t,u,m in old if m in locked]==[(t,u,m) for t,u,m in new if m in locked]
    free=[(t,m) for t,u,m in new if m not in locked]
    assert free and [m for t,m in free]==sorted(m for t,m in free)
    assert sorted((t,m) for t,u,m in new)==list(zip(x['times'],x['pitches']))
    return len(carried)

def compare(a,b):
    mask=set((b['flow'] or {}).get('slots',[]))
    arrival=len(a['slots'])-1
    if b['ending']:mask.add(arrival)
    assert len(a['slots'])==len(b['slots'])
    def rows(q):return q['physical']['rows']
    def contacts(q,condition,fingers=False):
        r=[p for p in rows(q) if condition(p)]
        return sorted(encode(x) for x in r) if fingers else keys(r)
    def changed(condition,fingers=False):return contacts(a,condition,fingers)!=contacts(b,condition,fingers)
    def allrows(r):return True
    def upper(r):return r['track']==2
    def lower(r):return not upper(r)
    def bass(r):return r['track']==0
    slots=[k for k,v in enumerate(a['slots']) if changed(lambda r:upper(r) and v['a']<=r['tick']<v['b'])]
    assigns=[k for k,v in enumerate(a['slots']) if changed(lambda r:upper(r) and v['a']<=r['tick']<v['b'],True)]
    def sub(q,indices,f):return sum(q['slots'][i][f] for i in indices)
    def delta(ii,f):return sub(b,ii,f)-sub(a,ii,f)
    lost=[x for x in a['literal'] if x not in b['literal']]
    prior=[i for i,(x,y) in enumerate(zip(a['lines'],b['lines'],strict=True))
           if x.get('prior') and x.get('prior')!=y.get('prior')]
    idx=set(range(len(a['slots'])))-mask
    return dict(midi=a['midi']!=b['midi'],fingers=a['fingers']!=b['fingers'],
        performed=changed(allrows),lower=changed(lower),lower_fingers=changed(lower,True),bass=changed(bass),
        written=a['bass']!=b['bass'],clock=a['physical']['tempo']!=b['physical']['tempo'],
        cut=a['physical']['cut']!=b['physical']['cut'],registration=a['registration']!=b['registration'],
        delay=a['info'].get('pause')!=b['info'].get('pause'),
        past=a['info'].get('before')!=b['info'].get('before'),
        changed_prior=len(prior),lost_marks=len(lost),changed_finish=arrival in slots,
        other_upper=bool(idx&set(slots)),other_assignments=bool(idx&set(assigns)),
        changed_slots=' '.join(map(str,slots)), unasked_slots=' '.join(map(str,sorted(idx&set(slots)))),
        body_delta=delta([0,1],'hits'),body_moving_delta=delta([0,1],'moves'),
        last_delta=delta([arrival],'hits'),last_late_delta=delta([arrival],'late'),other_delta=delta(idx,'hits'))

def main():
    stem=Path(sys.argv[1]).name
    path=OUT/(stem+'.json.gz')
    raw=gzip.decompress(path.read_bytes())
    data=json.loads(raw)
    assert data['lock']==PIN and data['method']==sha((HERE/'run54.py').read_bytes())
    jobs=locked()
    by={}
    recs=[]
    issues=[]
    reasons=Counter()
    rejects=[]
    overlap_losses=[]
    overlap_gains=[]
    for r in data['rows']:
        k=(r['index'],r['route'])
        q=dict(index=k[0],line=r['line'],route=k[1],instrument=r['instrument'],arm=r['arm'],status=r['status'])
        recs.append(q)
        if r['arm']=='plain':by[k]=r
        def issue(name):issues.append([*k,r['arm'],name])
        if 'midi' not in r:
            rejects.append(dict(q,reason=r.get('reason')))
            continue
        j=joins(jobs[k[0]],r)
        trace=r['trace']
        ending=r['ending'] or {}
        flow=r['flow'] or {}
        roll=trace.get('roll') or {}
        base=by[k]
        if 'midi' not in base:issue('missing natural control');continue
        flags=ending.get('issues',[])+flow.get('issues',[])
        if ending.get('mode')=='spread':
            q['carried']=validated_spread(r,base)
            q['all_ascending_assumption_flag']='changed spread pitches or releases' in flags
            flags=[x for x in flags if x!='changed spread pitches or releases']
        seam=roll.get('seam')
        if seam:
            z=keys(r['physical']['rows'])
            left,b,t,m=seam['left'],seam['bar'],seam['returned'],seam['m']
            assert seam['kind']=='repeat' and left<seam['off']<b<t
            assert (left,seam['off'],m,2) in z and any(a==b and h==0 for a,u,n,h in z)
            assert any(a==t and n==m and h==2 for a,u,n,h in z)
            assert audit.length(r['physical']['tempo'],seam['off'],t)>=49
            q['internal_seam']=seam['kind']
        assert not trace.get('link')
        for m in flags:issue(m)
        old=joins(jobs[k[0]],base)
        for prev,cur in zip(old,j,strict=True):
            if prev['ms80']!=cur['ms80']:
                out=overlap_gains if cur['ms80'] else overlap_losses
                out.append(dict(index=k[0],route=k[1],arm=r['arm'],slot=cur['slot'],
                        previous=prev['overlap'],now=cur['overlap'],pitch=cur['root'],
                        start=cur['start'],join=cur['join'],held=cur['held']))
        if any(not a['ok'] for a in j):
            if any(u['ok'] and not v['ok'] for u,v in zip(old,j)):issue('lost seventh')
            q['join_failures']=repr([(x['slot'],x['native'],x['issues']) for x in j if not x['ok']])
        if trace.get('reference',r['midi'])!=base['midi']:issue('changed reference')
        if r['parallel'] or r['unprepared']:issue('counterpoint')
        if r['arm']=='over_cut' and r['status']=='played':issue('cut crossing')
        if r['route']=='lead' and ending:issue('preview ending')
        if flow and r['arm']!='ordinary' and (roll['mode']!=r['arm'] or flow['slots']!=[0,1]):issue('wrong request')
        if ending and r['arm']!='ordinary' and ending['mode']!=r['arm']:issue('wrong ending')
        cmp=compare(base,r)
        if any(cmp[k] for k in ('registration','written','past','cut','lost_marks')):issue('prior, score, cuts or marked motions changed')
        if r['status']!='played' and any(cmp[k] for k in ('midi','fingers','clock','performed','delay')):issue('changed when declined')
        if r['status']=='played' and not cmp['performed']:issue('inaudible accepted')
        if not flow and ending and any(cmp[k] for k in ('lower','lower_fingers','other_upper','other_assignments','clock')):
            issue('changed nonterminal contacts')
        if r['status']=='declined':reasons.update([str(trace.get('attempts') or ['no candidate'])])
        q.update(cmp,sha=r['midi'],marks=len(r['marked']),literal=len(r['literal']),joins=len(j),
            tied=sum(a['ok'] for a in j),overlap80=sum(a['ms80'] for a in j),roll=roll.get('mode'),
            wanted_roll=(trace.get('wanted_roll') or {}).get('mode'),wanted_end=trace.get('wanted_end'),
            closing=ending.get('mode'),added=ending.get('added'),ring=ending.get('ring'),
            settle=ending.get('span'),outside=ending.get('outside'),flow_hits=flow.get('attacks'),
            min_gap=(flow.get('gaps') or [None])[0],max_gap=(flow.get('gaps') or [None])[-1],
            rate=(flow.get('rates') or [None])[0],attempt=trace.get('attempts'),
            break_ms=max([z['rest'] for z in flow.get('seams',[])],default=None),
            interval=max([abs(z['interval']) for z in flow.get('seams',[])],default=None))
    def summarize(rows):
        state=Counter(r['status'] for r in rows)
        done=[r for r in rows if 'sha' in r]
        def span(k):
            x=[r[k] for r in done if r.get(k)!=None]
            return [round(min(x),2),round(max(x),2)] if x else []
        totals={k:sum(r[k] for r in done) for k in ('midi','performed','fingers','written','bass','clock',
            'lower','lower_fingers','registration','changed_prior','delay','changed_finish','other_upper',
            'other_assignments','body_delta','last_delta','last_late_delta','other_delta',
            'marks','literal','lost_marks','joins','tied','overlap80')}
        return dict(n=len(rows),state=state,roll=Counter(q['roll'] for q in done if q['roll']),
            closing=Counter(q['closing'] for q in done if q['closing']),rates=Counter(q['rate'] for q in done if q['rate']),
            spans={k:span(k) for k in ('flow_hits','min_gap','max_gap','break_ms','interval','added','ring','settle')},
            **totals)
    result=dict(player=stem,pin=PIN,archive=data['archive'],capture=sha(raw),driver=data['method'],
        reporter=sha(Path(__file__).read_bytes()),overall=summarize(recs),issues=issues,refusals=rejects,
        reasons=reasons,overlap_losses=overlap_losses,overlap_gains=overlap_gains)
    routes=sorted(set(r['route'] for r in recs))
    board={}
    for route in routes:
        rr=[r for r in recs if r['route']==route]
        g={}
        for m in sorted(set(r['arm'] for r in rr)):
            arm=[r for r in rr if r['arm']==m]
            g[m]=summarize(arm)
            g[m]['instruments']={instr:sum(r['status']=='played' and r['instrument']==instr for r in arm)
                                 for instr in ('harpsichord','organ')}
            print(route,m,g[m]['state'],g[m]['roll'],g[m]['closing'])
        board[route]=g
    result['routes']=board
    with (HERE/(stem+'.csv')).open('w',newline='') as f:
        c=csv.DictWriter(f,list(dict.fromkeys(k for r in recs for k in r)))
        c.writeheader()
        c.writerows(recs)
    (HERE/(stem+'.json')).write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    print(result['overall'],issues[:10])

if __name__=='__main__':main()
