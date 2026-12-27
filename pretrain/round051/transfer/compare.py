"""Paired analysis on the R050 free decisions and R051 executed readings."""
from pathlib import Path
from collections import Counter
import sys,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import read,report,obligations,BASELINE,ENTRY
from read51 import HERE,BASE,OUT,LOCAL,sha,fp,encode,keys,init,jobs


def attacks(p,j):
    start=round(960*p['structure'][j]['t'])
    stop=start+round(960*p['structure'][j]['d'])
    return sorted((r['tick'],r['pitch'],r['end']) for r in p['physical']['rows'] if r['track']==2 and start<=r['tick']<stop)


def expected_sites(job,base,r):
    from r027 import memory27
    n=job['width']
    history=[z for stage in base['stages'] for z in stage['seen']]
    result=[]
    for f in r['free']:
        j=f['event']
        k=n+f['local']
        if n==4 or f['depth']<8 or not f['prefix']:continue
        assert f['written'] and history[k]['written']==history[k-n]['written']
        rows=history[:k][-16:]
        x=[z['x'] for z in rows]
        delta=memory27.score(x,n,'full')
        draw=f['original_draw']
        def choice(d):
            y=[draw[0],draw[1]-d/2,draw[2]+d/2]
            return max(range(3),key=y.__getitem__)
        result.append(dict(event=j,local=f['local'],depth=len(rows),lag=n,baseline=choice(0),choice=choice(delta),
                       cue=int(x[-n][0]+.5),delta=delta,changed=choice(delta)!=choice(0),
                       muted=choice(memory27.score(x,n,'cue-muted')),recent=choice(memory27.score(x,n,'recent'))))
    return result


def equivalent(base,trial,change_log=False,previous=False):
    """No edits to musical state. Canonicalize only the permitted new metadata."""
    ref=json.loads(encode(base))
    cur=json.loads(encode(trial))
    if 'digest' in cur['timing']:
        cur.pop('proof')
        cur['timing']['digest']=cur.pop('only_proof_removed')
        # Both references separately verified against their actual previous bodies.
        if previous:cur['timing']['before']=ref['timing']['before']
    if change_log:
        for r in (ref,cur):
            log=r['memory']['memory42']
            for k in ('status','offers','attempts'):
                del log[k]
    return ref==cur


def key_delta(a,b,slot):
    import keyaudit
    def differences(j):
        x,y=attacks(a,j),attacks(b,j)
        old,new=sorted((m,t,end) for t,m,end in x),sorted((m,t,end) for t,m,end in y)
        if [v[0] for v in old]!=[v[0] for v in new]:return dict(old=x,new=y)
        clock=keyaudit.clock(a['physical']['tempo'])
        return [dict(midi=m,on_ticks=[t,u],off_ticks=[e,f],delta_ms=round((clock(u)-clock(t))/960000,6))
               for (m,t,e),(_,u,f) in zip(old,new) if t!=u or e!=f]
    return {str(j):differences(j) for j in range(slot,len(a['seen'])) if attacks(a,j)!=attacks(b,j)}


def probe(base,j,n):
    from r027 import memory27
    a=base['stages'][-1]
    draw=a['observed'][str(j)]
    past=[z['x'] for stage in base['stages'][:-1] for z in stage['seen']]
    xs=(past+[z['x'] for z in a['seen'][:j]])[-16:]
    def test(xs,mode):
        d=memory27.score(xs,n,mode)
        y=[draw[0],draw[1]-d/2,draw[2]+d/2]
        return dict(delta=d,choice=ENTRY[max(range(3),key=y.__getitem__)])
    results={m:test(xs,m) for m in memory27.MODES}
    xs=[list(x) for x in xs]
    xs[-n][0]*=-1
    results['inverted']=test(xs,'full')
    return dict(draw=draw,score_controls=results)


def tests(i,job,base,candidate,reference,trial):
    n=job['width']
    row=dict(index=i,width=n,line=job['line'],board=reference['board'],route=job['route'],
             before=reference['status'],after=trial['status'])
    if row['before']!='played' or row['after']!='played':return row
    opening=job['route']=='stream'
    a,b=base['stages'][-1],candidate['stages'][-1]
    assert len(base['stages'])==len(candidate['stages'])
    checks={}
    if opening:
        old,cur=base['stages'][0],candidate['stages'][0]
        checks['prior_exact']=equivalent(old,cur)
        checks['prior_sound']=old['physical']==cur['physical'] and old['midi']==cur['midi']
        checks['prior_trajectory']=all(old[x]==cur[x] for x in ('structure','seen','cadences','counterpoint','registration','source_fingers','timeline'))
        checks['prior_digest']=cur['only_proof_removed']==old['timing']['digest']
        proof=cur.get('proof')
        row['proof']=proof
        checks['proof_width']=proof==(n if n not in (4,8) else None)
        checks['prior_reference']=b['timing']['before']==cur['timing']['digest'] and a['timing']['before']==old['timing']['digest']
        checks['final_closed']=b.get('proof') is None
    offers=expected_sites(job,base,reference)
    log=b['memory'].get('memory42',{})
    attempted=log.get('attempts',[])
    actual=log.get('offers',[])
    known={x['event']:x for x in offers}
    extra=[x['event'] for x in actual if x['event'] not in known]
    missing=sorted(set(known)-{x['event'] for x in actual})
    checks['all_known']=not extra
    for r in actual:
        x=known.get(r['event'])
        if not x:continue
        checks['match_'+str(r['event'])]=(all(r[k]==x[k] for k in ('event','depth','lag','choice','baseline','cue'))
               and abs(r['delta']-x['delta'])<1.e-9 and (r.get('kind')=='ground51')==(n not in (4,8)))
    if log:checks['reference']=log['reference']==a['midi']
    label=log.get('status','none')
    executed=label=='accepted'
    changed_midi=a['midi']!=b['midi']
    changed_notes=keys(a['physical']['rows'])!=keys(b['physical']['rows'])
    altered=[j for j in range(len(a['seen'])) if attacks(a,j)!=attacks(b,j)]
    changed_flags=[j for j,(v,w) in enumerate(zip(a['seen'],b['seen'],strict=True)) if v['x'][0]!=w['x'][0]]
    row.update(status=label,possible=len(offers),offered=len(actual),missing=missing,extra=extra,
              switched=sum(x['choice']!=x['baseline'] for x in actual),attempts=attempted,
              decision_cue=sum(x['choice']!=x['muted'] for x in offers),decision_recent=sum(x['choice']!=x['recent'] for x in offers),
              changed_midi=changed_midi,changed_notes=changed_notes,altered=altered,changed_flags=changed_flags,
              hands=a['physical']['rows']!=b['physical']['rows'],results=actual)
    checks['status']=executed==changed_midi==changed_notes
    checks['earlier_or_unrelated']=all(a[x]==b[x] for x in ('seed','structure','cadences','registration','protected','omit','by_join','judge','counterpoint','motions'))
    checks['clock']=a['physical']['tempo']==b['physical']['tempo'] and a['physical']['cut']==b['physical']['cut']
    checks['join']=all(a['timing'].get(k)==b['timing'].get(k) for k in ('keep','pause_ms','resolved','owed','mode','refusals'))
    checks['retained']=obligations(job,a)==obligations(job,b)
    def project(p,predicate):return sorted(encode(r) for r in p['physical']['rows'] if predicate(r))
    def same(fn):return project(a,fn)==project(b,fn)
    checks['left']=same(lambda r:r['track']!=2)
    checks['finish']=same(lambda r:r['tick']>=round(a['structure'][-1]['t']*960))
    frozen=[(round(t['t']*960),round((t['t']+t['d'])*960)) for j,t in enumerate(a['structure']) if j in a['protected']]
    checks['protected']=same(lambda r:any(r['tick']<end and r['end']>start for start,end in frozen))
    if not executed:
        checks['idle_exact']=equivalent(a,b,n not in (4,8) and bool(actual),opening)
        checks['idle']=all(a[k]==b[k] for k in ('timeline','physical','source_fingers','seen','midi'))
        if 'digest' in a['timing']:checks['idle_digest']=b['only_proof_removed']==a['timing']['digest']
    else:
        j=log['event']
        old,new=[v[1] for v in attacks(a,j)],[v[1] for v in attacks(b,j)]
        start=round(a['structure'][j]['t']*960)
        end=start+round(a['structure'][j]['d']*960)
        checks['prefix']=same(lambda r:r['tick']<start) and a['seen'][:j]==b['seen'][:j]
        checks['pitch']=old!=new
        checks['chosen']=bool(j in known and known[j]['changed'] and b['lines'][j]['entry14']==ENTRY[known[j]['choice']])
        checks['log_pitches']=log['before']==old and log['after']==new
        row.update(delta=key_delta(a,b,j),**probe(base,j,n))
        row.update(event=j,before_keys=old,after_keys=new,later=[x for x in altered if x>j],
                   later_hand_changed=not same(lambda r:r['tick']>=end),activity_at_target=j in changed_flags,
                   previous_flag_matters=known[j]['muted']!=known[j]['choice'] if j in known else None)
    row.update(issues=[k for k,x in checks.items() if not x])
    return row


def aggregate(rows):
    valid=[r for r in rows if 'status' in r]
    return dict(jobs=len(rows),paired=len(valid),possible=sum(r['possible'] for r in valid),
        opportunities=sum(r['possible']>0 for r in valid),offered=sum(r['offered'] for r in valid),
        offers_in=sum(r['offered']>0 for r in valid),attempted=sum(len(r['attempts']) for r in valid),
        states=Counter(r['status'] for r in valid),refusals=Counter(a['reason'] for r in valid for a in r['attempts'] if 'reason' in a),
        **{k:sum(r.get(k,0) for r in valid) for k in ('switched','changed_notes','changed_midi','hands','decision_cue',
              'decision_recent','activity_at_target','later_hand_changed')},
        missing=sum(len(r['missing']) for r in valid),extra=sum(len(r['extra']) for r in valid),
        issues=Counter(k for r in valid for k in r['issues']))


def main():
    name=Path(sys.argv[1]).name
    pin=sys.argv[2]
    assert json.loads((OUT/(name+'.json')).read_bytes())['extra']==sha((HERE/'candidate.py').read_bytes())
    before,h=read()
    after,t=read(name,pin)
    base_doc,base_data=report()
    trial_doc,trial_data=report(name,pin)
    init(BASE)
    data=jobs()
    result=[tests(i,*args) for i,args in enumerate(zip(data,before,after,base_data,trial_data,strict=True))]
    raw=encode(result)
    subset=[r for r in result if r['width'] not in (4,8)]
    def split(rows,by):
        return {k:aggregate([r for r in rows if r[by]==k]) for k in sorted(set(r[by] for r in rows))}
    summary=dict(baseline=h,trial=t,archive=pin,panel=sha((HERE/'panel.json').read_bytes()),method=sha(Path(__file__).read_bytes()),
       details=sha(raw),totals=aggregate(result),new_lengths=aggregate(subset),by_width=split(result,'width'),
       new_by_route=split(subset,'route'),new_by_instrument=split(subset,'board'),
       changed=[r for r in result if r.get('changed_midi')],refusals=[r for r in result if r.get('status')=='declined'],
       issues=[r for r in result if 'status' not in r or r.get('issues') or r.get('missing') or r.get('extra')])
    (OUT/(name+'-pairs.json')).write_bytes(raw)
    (HERE/(name+'-pairs.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(summary['totals'],summary['new_lengths'])
    print('changed',[(r['index'],r['width'],r['route'],r['board'],r.get('event'),r.get('before_keys'),r.get('after_keys')) for r in summary['changed']])
    print('issues',[(r['index'],r.get('issues'),r.get('missing'),r.get('extra')) for r in summary['issues']])
    with (HERE/(name+'-pairs.csv')).open('w') as f:
        cols='index line width route board before after proof possible offered switched status event changed_midi hands altered changed_flags later_hand_changed decision_cue decision_recent attempts issues'.split()
        wr=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore',lineterminator='\n')
        wr.writeheader()
        wr.writerows(result)


if __name__=='__main__':main()
