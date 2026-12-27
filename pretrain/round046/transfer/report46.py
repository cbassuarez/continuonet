"""Reconstruct physical keys, marked motions, promised targets and written support."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read46 import HERE,LOCAL,DATA,ARCHIVES,FROZEN,PINS,sha,fp,jobs,encode
PREV=HERE.parents[1]/'round045/transfer'
sys.path.insert(0,str(PREV))
import measure,pairs,audit,compare


def prior_and_marks(p,d):
    releases={(v['end'],v['pitch']) for v in p['rows'] if v['track']==2}
    attacks={(v['tick'],v['pitch']) for v in p['rows'] if v['track']==2}
    marks=[]
    symbolic=[]
    misses=[]
    binds=[]
    unkept=[]
    mismatch=[]
    for c in p['cadences']:
        i,j=c['approach'],c['arrival']
        for role,k,x,y in c['motions']:
            key=(c['level'],i,j,role,k,x,y)
            t=d['bounds'][j][0]
            rank=(p['structure'][i]['voicing'][k],p['structure'][j]['voicing'][k])==(x,y)
            release=(t,x) in releases
            hit=(t,y) in attacks
            symbolic.append(key)
            if rank and release and hit:marks.append(key)
            else:misses.append(dict(mark=key,tick=t,rank=rank,release=release,hit=hit))
    assert len(p['lines'])==len(d['bounds'])
    for i,g in enumerate(p['lines']):
        if g.get('action')=='bind' and i+1<len(p['lines']):
            claim=[g.get('rank'),(g.get('keys') or [None])[-1]]
            if p['lines'][i+1].get('prior')!=claim:
                mismatch.append(dict(slot=i,expected=claim,logged=p['lines'][i+1].get('prior')))
        if not g.get('prior'):continue
        r,m=g['prior']
        t=d['bounds'][i][0]
        pitch=p['structure'][i]['voicing'][r] if 0<=r<len(p['structure'][i]['voicing']) else None
        key=(i,r,m)
        hit=(t,m) in attacks
        strikes=g.get('strikes',())
        witnessed=bool(0<=r<len(strikes) and any(x==m and a==t for x,a,z in strikes[r]))
        source=p['lines'][i-1] if i else {}
        linked=source.get('action')=='bind' and source.get('rank')==r and (source.get('keys') or [None])[-1]==m
        if pitch==m and hit and witnessed and linked:binds.append(key)
        else:unkept.append(dict(prior=key,tick=t,assigned=pitch,attacked=hit,witnessed=witnessed,linked=linked))
    return dict(marks=sorted(marks),outgoing=[x for x in marks if x[1]-1 in d['approaches']],
                symbolic=sorted(symbolic),misses=misses,binds=binds,unkept=unkept,bind_link_errors=mismatch)


def boundary(p,d):
    structural=[[round(960*s['t']),round(960*(s['t']+s['d'])),s['b']] for s in p['structure']]
    guide=[[round(960*s[1]),round(960*(s[1]+s[2])),s[0]] for s in p['boundaries']]
    bass=sorted([n['tick'],n['pitch']] for n in p['rows'] if n['track']==0)
    entrances=[[a,m] for a,b,m in d['bounds']]
    bass_rows=sorted((n['tick'],n['end']) for n in p['rows'] if n['track']==0)
    fit=all(a==x and x<y<=b for (a,b,m),(x,y) in zip(d['bounds'],bass_rows))
    return dict(written=d['bounds']==structural,guide=guide==d['bounds'],keys=bass==entrances,bass_fit=fit,
               extent=round(p['length']*960)==d['bounds'][-1][1],
               contained=all(0<=n['tick']<n['end']<=d['bounds'][-1][1] for n in p['rows']))


def join(c,d,p,i):
    result=audit.join(c,d,p,i)
    last=d['approaches'][-1]
    if i==last:result['role']='terminal' if d['terminal'] else 'before_tonic'
    x,y,root=d['bounds'][i+1]
    media=(y-x)//5
    held=result['held']
    heard=[r['pitch'] for r in p['rows'] if r['track']==2 and r['tick']<=x+media<r['end']]
    home,=[m for m in p['structure'][i+1]['voicing'] if m%12==p['structure'][i+1]['degrees']['3']]
    third_on=next((r['tick'] for r in p['rows'] if r['track']==2 and r['pitch']==home
                   and r['tick']<=x+media<r['end']),None)
    result.update(carried=bool(held and held['tick']<d['bounds'][i][0]),heard=sorted(heard),
                  third_delay_ticks=third_on-x if third_on is not None else None,
                  prior_grip=p['structure'][i-1]['voicing'],seventh_in_prior=result['root'] in p['structure'][i-1]['voicing'])
    return result


def inspect(item,p):
    idx,c,d=item
    assert p['index']==idx
    cfg=c['cfg']
    r=dict(index=idx,design=c['design'],degree=c['degree'],instrument=cfg['instrument'],passes=cfg['passes'],
           ending='terminal' if d['terminal'] else 'before_tonic',short=d['short'],prepared=d['prepared'],
           status=p['status'],ok=False,strict=False,joins=[],marks=[],outgoing=[],slots=[],symbolic=[],
           binds=[],unkept=[],misses=[])
    if p['status']!='played':
        r['reason']=p.get('reason',p.get('error'))
        return r
    assert fp(p['rows'])==p['fingers']
    js=[join(c,d,p,i) for i in d['approaches']]
    known=p['recognized']==d['approaches']
    native=p['complete'] is True
    ok=native and known and all(j['ok'] for j in js)
    evidence=prior_and_marks(p,d)
    n=boundary(p,d)
    slots=[measure.measure(p,d,i) for i in range(d['positions'])]
    counts=measure.add(slots)
    assert counts['right']==len(p['actions'])
    end=p['structure'][-1]
    t=round(end['t']*960)+round(end['d']*960)//5
    actual={v['pitch'] for v in p['rows'] if v['track']==2 and v['tick']<=t<v['end']}
    clean=not p['parallels'] and not p['unprepared'] and not p['physical']['missing'] and not p['physical']['unresolved_exact']
    log=p['new'].get('rehearsal43',{})
    r.update(known=known,native=native,ok=ok,joins=js,midi=p['midi'],**evidence,
             clean=clean,bounds=n,transfers=sum('transfer' in v for v in p['rows']),
             rehearsal=log.get('mode'),lead46=bool(log.get('lead46')),
             slots=slots,right=counts['right'],counts=counts,end_missing=sorted(set(end['voicing'])-actual))
    r['strict']=ok and clean and all(n.values()) and not r['unkept'] and not r['misses'] and not r['bind_link_errors']
    return r


def read(player):
    data=(DATA/(player.name+'.json')).read_bytes()
    doc=json.loads(data)
    assert doc['frozen']==FROZEN and doc['driver']==sha((HERE/'read46.py').read_bytes())
    assert doc['archive']==sha(player.with_suffix('.zip').read_bytes())==ARCHIVES[str(player.relative_to(LOCAL))]
    rows=[inspect(item,p) for item,p in zip(jobs(),doc['results'],strict=True)]
    return rows,doc['results'],dict(player=player.name,archive=doc['archive'],capture=sha(data),
        driver=doc['driver'],frozen=FROZEN)


def tally(group):
    js=[j for r in group for j in r['joins']]
    return dict(n=len(group),played=sum(r['status']=='played' for r in group),
             whole=sum(r['ok'] for r in group),strict=sum(r['strict'] for r in group),
             joins=len(js),complete=sum(j['ok'] for j in js),held=sum(bool(j['held']) for j in js),
             carried=sum(j['carried'] for j in js),available=sum(j['seventh_in_prior'] for j in js),
             exact_third_at_probe=sum(j['third_delay_ticks'] is not None for j in js),
             latest_third_ticks=max((j['third_delay_ticks'] for j in js if j['third_delay_ticks'] is not None),default=None),
             third_misses=sum('third' in j['issues'] for j in js),support=sum(j['ms80'] for j in js))


def summarize(group):
    s=measure.summary(group)
    s.update(totals=tally(group),
      by={f'{k}={v}':tally([r for r in group if r[k]==v])
          for k in ('short','prepared','ending','degree','instrument') for v in sorted({r[k] for r in group})},
      rehearsal=Counter(r.get('rehearsal') or 'none' for r in group),
      below_80ms=[dict(index=r['index'],slot=j['slot'],sides_ms=[round(m,3) for m in j['overlap']])
                  for r in group for j in r['joins'] if j['ok'] and not j['ms80']],
      lead46=[r['index'] for r in group if r.get('lead46')],
      written_failures={r['index']:r['bounds'] for r in group if 'bounds' in r and not all(r['bounds'].values())},
      unkept={r['index']:r['unkept'] for r in group if r['unkept']},
      bind_link_errors={r['index']:r['bind_link_errors'] for r in group if r.get('bind_link_errors')},
      misses={r['index']:r['misses'] for r in group if r['misses']},
      symbolic=sum(len(r['symbolic']) for r in group),literal=sum(len(r['marks']) for r in group),
      promises=sum(len(r['binds'])+len(r['unkept']) for r in group),kept=sum(len(r['binds']) for r in group))
    return s


def gaps(p,r):
    log=p.get('new',{}).get('rehearsal43',{})
    outcomes=[]
    for j in r['joins']:
        if j['ok']:continue
        i=j['slot']
        before,cur,nxt=p['structure'][i-1:i+2]
        t,k,u=j['start'],j['join'],j['stop']
        start=round(before['t']*960)
        held=j['root']
        keys=sorted((n['tick'],n['end'],n['pitch']) for n in p['rows']
                    if n['track']==2 and n['tick']<u and n['end']>start)
        root_notes=[v for v in keys if v[2]%12==held%12]
        third=nxt['degrees']['3']
        thirds=[v for v in keys if v[2]%12==third and v[0]<u and v[1]>k]
        outcomes.append(dict(approach=i,role=j['role'],bounds=[start,t,k,u],grips=[s['voicing'] for s in (before,cur,nxt)],
             bass=[s['b'] for s in (before,cur,nxt)],held_pitch=held,root_notes=root_notes,
             third=third,third_notes=thirds,probe=k+(u-k)//5,sounded=j['heard'],
             issues=j['issues'],native=j['native']))
    failed=Counter(a.get('reason') for a in log.get('refusals',[]))
    return dict(index=r['index'],design=r['design'],instrument=r['instrument'],degree=r['degree'],
            short=r['short'],prepared=r['prepared'],rehearsal=log.get('mode'),
            extended_attempt=sum(bool(a.get('lead46')) for a in log.get('refusals',[])),
            rejects=failed,unkept=r['unkept'],off_seam=r['misses'],bad_joins=outcomes)


def contrast(left,right):
    score,paired=pairs.compare_arm(left,right,True)
    bind_diff=[]
    strict_gains=[]
    strict_losses=[]
    turns=Counter()
    for a,b,p,q in zip(left[0],right[0],left[1],right[1],strict=True):
        i=a['index']
        old=set(a['binds'])
        new=set(b['binds'])
        failed={tuple(x['prior']) for x in a['unkept']}
        bad={tuple(x['prior']) for x in b['unkept']}
        bind_diff.append(dict(index=i,kept=len(old&new),lost=sorted(old-new),added=sorted(new-old),
                        newly_fulfilled=sorted(failed&new),abandoned_error=sorted(failed-new-bad)))
        if a['strict'] and not b['strict']:strict_losses.append(i)
        if b['strict'] and not a['strict']:strict_gains.append(i)
        prior=p.get('new',{}).get('turn45')
        current=q.get('new',{}).get('turn45')
        if prior or current:
            if not prior:turns['new']+=1
            elif not current:turns['lost']+=1
            elif all(prior[k]==current[k] for k in ('slot','notes','fingers')):turns['same']+=1
            else:turns['other']+=1
    score.update(bind_comparison=dict(kept=sum(z['kept'] for z in bind_diff),
        lost=sum(len(z['lost']) for z in bind_diff),added=sum(len(z['added']) for z in bind_diff),
        changes=[z for z in bind_diff if any(z[k] for k in ('lost','added','abandoned_error'))]),
        original_valid_same=sum(x['strict'] and y['strict'] and compare.same_schedule(p,q)
                               for x,y,p,q in zip(left[0],right[0],left[1],right[1],strict=True)),
        exact={k:sum(k in p and k in q and p[k]==q[k] for p,q in zip(left[1],right[1],strict=True))
               for k in ('midi','structure','actions','rows','fingers','tempo','registration','lines','cadences')},
        identical_lower=sum(p['status']==q['status']=='played' and
                    [r for r in p['rows'] if r['track']!=2]==[r for r in q['rows'] if r['track']!=2]
                    for p,q in zip(left[1],right[1],strict=True)),
        identical_turns=[p['index'] for p,q in zip(left[1],right[1],strict=True)
                         if p.get('new',{}).get('turn45') and p['new']['turn45']==q['new'].get('turn45')],
        strict_gains=strict_gains,strict_losses=strict_losses,turn45=turns)
    return score,paired


def main():
    left,right=[read(LOCAL/rel) for rel in ARCHIVES]
    a,b=left[0],right[0]
    old,new=summarize(a),summarize(b)
    paired,detail=contrast(left,right)
    bad=[gaps(p,r) for p,r in zip(right[1],b,strict=True) if not r['strict']]
    record=dict(pins=dict(previous=left[2],current=right[2],dependencies=PINS,
         r045={k:sha((PREV/k).read_bytes()) for k in ('measure.py','pairs.py','read45.py')},
         evaluator=sha(Path(__file__).read_bytes())),r045=old,r046=new,paired=paired,remaining=bad,
         changed=[v for v in detail if not v['same']])
    complete=encode(dict(r045=a,r046=b,paired=detail))
    (DATA/'comparison.json').write_bytes(complete)
    record['pins']['comparison']=sha(complete)
    (HERE/'results.json').write_text(json.dumps(record,indent=1)+'\n')
    for label,s in [('R045',old),('R046',new)]:
        print(label,{k:s[k] for k in ('totals','lead46','written_failures','unkept','misses',
                                        'symbolic','literal','promises','kept','motions','counts')})
    print({k:v for k,v in paired.items() if k not in ('slots','passages','by_role')})


if __name__=='__main__':main()
