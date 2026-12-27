"""Re-read the paired schedules, including every carried key and motion, from native MIDI."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run61 import *
from r029 import join29
from r044 import back44
from r055 import guard55
from r042 import memory42
from r024.ledger24 import canonical,fingerprint
from statistics import median
st._observed=observed
prior58=read(PRE/'round058/brush/results.json','36913abe752d1a5e9d7c2a39e82ed7fa82d8df85337e7cd71e3eb89c92328fa5')['rows']

def report(p):
    raw=reader.verified60(p)
    notes,tempo,ppq=dec=st.keyaudit.decode(raw)
    assert ppq==960 and st.keyaudit.scan(*dec)['passed']
    hands=p['fingering']['assignments']
    assert st.substitution15.verify(*dec,hands)
    assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in hands)==notes
    return dict(midi=digest(raw),hands=fingerprint(hands),evidence=p['round024']['evidence'],contacts=len(notes))
def inspect(k,cfg,n,ref):
    p,orig=pickle.loads(gzip.decompress((LOC/(k+'.pkl.gz')).read_bytes()))
    q,attempts=pickle.loads(gzip.decompress((LOC/(k+'.return.gz')).read_bytes()))
    a,b,c=map(report,(p,orig,q))
    before,after=[u['strokes24'] for u in (orig,q)]
    assert before['declines']==after['declines']
    assert after['reference']==a['midi'] and after['source_evidence']==a['evidence']
    assert st.verify(q)==reader.verified60(q) and st.verify(orig)==reader.verified60(orig)
    v=Counter(x['reason'] for x in before['declines'])
    out=dict(id=k,config=fingerprint(cfg),instrument=cfg['instrument'],source=a,full=b,result=c,original_reasons=v)
    if n:
        i=int(k[-2:])
        out.update(r058_line=prior58[i]['line'],matches_r058=a['midi']==prior58[i]['source'])
    if before['applied']:
        assert b==c
        out.update(route='original')
        return out
    assert a['midi']==b['midi'] and a['hands']==b['hands']
    slots=[]
    for d in before['declines']:
        if d['reason'] not in reduced61.ELIGIBLE:continue
        i=d['slot']
        try:right,free=reduced61._group(p,i)
        except st.Decline as exc:
            slots.append(dict(i=i,gate=str(exc)))
            continue
        s=p['structure'][i]
        assert s['event'] not in memory42.protected(p)
        anchor='free' if len(free)==3 else ('incoming' if right and min(a['on'] for a in right)<s['t'] else 'outgoing')
        slots.append(dict(i=i,free=len(free),anchor=anchor))
    out.update(screen=slots,attempts=attempts)
    if not after['applied']:
        assert b==c
        out.update(route='declined')
        return out
    change=after['change']
    i=change['slot']
    s=p['structure'][i]
    eligible=next(t for t in slots if t['i']==i)
    assert 'free' in eligible
    t0,t1=st._tick(s['t']),st._tick(s['t']+s['d'])
    assert a['midi']!=c['midi'] and change['cut']==t0
    for field in ('bass','registration','trajectory','tempo','plans','mr09','counterpoint','structure','cadential',
                  'time_signature','length','temperament','history'):
        assert canonical(p.get(field))==canonical(q.get(field)),field
    for field in ('performance54','prior52','memory42','clauses','details','ground28','back44','return40'):
        assert canonical(p['round024'].get(field))==canonical(q['round024'].get(field)),field
    for j,(v,u) in enumerate(zip(p['voicelines'],q['voicelines'],strict=True)):
        def remaining(x):return {k:v for k,v in x.items() if j!=i or k not in st.HEARING}
        assert canonical(remaining(v))==canonical(remaining(u))
    def fixed(x):
        return sorted(canonical(n) for n in x['actions'] if n['i']!=i or n['hand']=='L')
    assert fixed(p)==fixed(q)
    raw=reader.verified60(q)
    notes,tempo,ppq=st.keyaudit.decode(raw)
    clock=st.keyaudit.clock(tempo)
    ms=lambda t:(clock(t)-clock(t0))/960000
    assert tempo==st.keyaudit.decode(reader.verified60(p))[1]
    def hand(x):return x['fingering']['assignments']
    def heard(x):
        return [n for n in hand(x) if n['track']==2 and n['tick']<t1 and n['end']>t0]
    old,new=heard(p),heard(q)
    assert len(old)==3
    repeated=sorted(m for m,cnt in Counter(n['pitch'] for n in new).items() if cnt>1)
    w=len(repeated)
    assert w in (2,3)
    run=sorted([n for n in new if n['pitch'] in repeated],key=lambda n:n['tick'])
    h=len(run)//w
    assert (w,h) in ((2,2),(2,3),(3,2))
    assert c['contacts']-a['contacts']==w*(h-1)
    assert [n['pitch']for n in run]==repeated+repeated[::-1]+(repeated if h==3 else [])
    def others(x):
        return sorted(canonical(n) for n in hand(x) if not(n['track']==2 and n['pitch']in repeated and t0<=n['tick']<t1))
    assert others(p)==others(q)
    for m in repeated:
        parent,=[n for n in old if n['pitch']==m]
        part=[n for n in run if n['pitch']==m]
        assert parent['tick']>=t0 and parent['end']<=t1 and 'transfer' not in parent
        assert dict(part[-1],tick=parent['tick'])==parent
        assert all(dict(n,tick=parent['tick'],end=parent['end'])==parent for n in part)
    assert min(n['tick'] for n in run)>=t0 and max(n['end'] for n in run)<=t1
    assert all(ms(n['end'])-ms(n['tick'])>=60 for n in run)
    groups=[run[g:g+w] for g in range(0,len(run),w)]
    gaps=[ms(b[0]['tick'])-max(ms(n['end']) for n in a) for a,b in zip(groups,groups[1:])]
    assert min(gaps)>=70
    on=[ms(n['tick']) for n in run]
    assert min(b-a for a,b in zip(on,on[1:]))>=60
    anchor=[n for n in new if n['pitch']not in repeated]
    assert len(anchor)==3-w
    if anchor:
        assert anchor[0]['tick']<run[0]['tick'] and ms(anchor[0]['end'])>=on[-1]+95
    assert all(min(n['end']for n in group)>group[-1]['tick']for group in groups)
    bass,=[n for n in hand(q) if n['track']==0 and n['tick']==t0]
    assert ms(bass['end'])>=on[-1]+50
    assert all(ms(n['end'])>=on[-1]+95 for n in groups[-1])
    required=join29.sevenths(p,None)
    join29.complete(q,required,hand(q))
    guard55.support(p,q,None)
    marks={x for x in back44.motions(p) if back44.physical(p,x)}
    assert not back44.lost(q,marks)
    binds=[(st._tick(p['structure'][j]['t']),v['prior'][-1]) for j,v in enumerate(p['voicelines']) if v.get('prior')]
    def holds(x):return [(m,t) for t,m in binds if any(r['pitch']==m and r['tick']==t and r['track']==2 for r in hand(x))]
    assert holds(p)==holds(q)
    assert (change['reduced61']['width'],change['reduced61']['turns'])==(w,h)
    assert change['observed']['moving_lifts_ms']==[round(g,3)for g in gaps]
    return dict(out,route=f'{w}x{h}',slot=i,event=s['event'],anchor=eligible['anchor'],added=w*(h-1),
                initial=before['declines'][i]['reason'],transfers=sum('transfer'in r for r in hand(q)),sevenths=len(required),
                motions=len(marks),bindings=len(holds(q)),group_lifts_ms=[round(g,3)for g in gaps],
                first_to_last_ms=round(on[-1]-on[0],3),added_fingers=[r['finger'] for r in run])
def total(rows):
    d=[r for r in rows if r['route']!='original']
    changed=[r for r in rows if 'added' in r]
    def dist(xs):
        return [min(xs),median(xs),max(xs)] if xs else None
    return dict(jobs=len(rows),routes=Counter(r['route']for r in rows),new=len(changed),
        original_refusals=sum((Counter(r['original_reasons']) for r in d),Counter()),
        candidates=Counter(a.get('anchor',a.get('gate')) for r in d for a in r['screen']),
        with_candidates=sum(any('free'in s for s in r['screen']) for r in d),
        return_refusals=Counter(e['reason'] for r in d for e in r['attempts'] if 'turns'in e),
        by_keyboard=Counter(r['instrument']for r in changed),initial=Counter(r['initial']for r in changed),
        anchors=Counter(r['anchor']for r in changed),new_ids=[r['id']for r in changed],
        same_as_r058=sum(r.get('matches_r058',False)for r in rows) if 'r058_line'in rows[0] else None,
        selected_lines=sorted(set(r['r058_line']for r in changed if 'r058_line'in r)),
        lifts_min_med_max=dist([g for r in changed for g in r['group_lifts_ms']]),
        duration_min_med_max=dist([r['first_to_last_ms']for r in changed]),
        **{k:sum(r[k]for r in changed) for k in ('sevenths','motions','transfers','added','bindings')})
if __name__=='__main__':
    for flag in (True,False):
        rows=[inspect(*job) for job in cases(flag)]
        summary=total(rows)
        print(summary,flush=True)
        save(D/('transfer.json' if flag else 'development.json'),dict(archive=ZIP,runtime=PIN,summary=summary,rows=rows))
