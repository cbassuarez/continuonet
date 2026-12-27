"""Reconstruct the protected motion independently and exercise both guard layers."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,OUT,PLAYER,t,read,enter


def tick(x):
    return round(x*960)


def need(ok,why):
    if not ok:
        raise ValueError(why)


def action(n):
    return tick(n['on']),2 if n['hand']=='R' else 0 if n['bass'] else 1,n['m']


def key(n):
    return n['tick'],n['track'],n['pitch']


def index(rows,f):
    out={f(n):n for n in rows}
    need(len(out)==len(rows),'duplicate attack')
    return out


def locked(p,q,i):
    """No planner trace, stored digests or native comparisons used here."""
    s,b=p['structure'][i:i+2]
    cut,j,stop=map(tick,(s['t'],b['t'],b['t']+b['d']))
    need(p['structure'][:i]==q['structure'][:i],'earlier voicing')
    need(set(s['degrees'])=={3,6,7} and set(b['degrees'])=={3,5,8},'figures')
    old,new=(index([n for n in piece['actions'] if n['hand']!='R' or tick(n['on'])<cut],action)
             for piece in (p,q))
    need(old.keys()==new.keys(),'attack identities')
    delta=[k for k in old if old[k]!=new[k]]
    need(len(delta)==1,'change count')
    label,=delta
    start,h,m=label
    x,y=old[label],new[label]
    need(h==2 and start<cut and x['i']<i,'right before approach')
    need(dict(x,end=y['end'],through=y['through'])==y,'attack attribution')
    original,end=tick(x['end']),tick(y['end'])
    need(start<cut and 5*(original-cut)>j-cut and original<=j and 5*(end-j)>stop-j,'duration')
    need(y['through']==max(n['event'] for n in q['structure'] if tick(n['t'])<end),'through')
    need(m%12==s['degrees'][7]==b['b']%12 and m in s['voicing'],'root')
    a,d=[n['voicing'] for n in q['structure'][i:i+2]]
    need(m in a and m in d and a.index(m)==d.index(m),'root rank')
    for piece,actions in ((p,old),(q,new)):
        fingers=index([r for r in piece['fingering']['assignments'] if r['track']!=2 or r['tick']<cut],key)
        need(fingers.keys()==old.keys(),'finger identities')
        need(all(n['end']==tick(actions[k]['end']) and n['hand']==actions[k]['hand']
                 for k,n in fingers.items()),'finger contact')
        need('transfer' not in fingers[label],'host transfer')
        if piece is p:
            expected=dict(fingers)
            expected[label]=dict(fingers[label],end=end)
        else:
            need(fingers==expected,'assignments')
    return dict(approach=i,tick=start,slot=x['i'],pitch=m,original=original,end=end,
                join=j,finger=expected[label]['finger'])


def native(p,q,i):
    from r039 import hold39
    cut=tick(p['structure'][i]['t'])
    record=hold39.extension(p,q,cut,i)
    hold39.locked(p,q,cut,record)
    return record


def challenge(p,q,i,host):
    result={}
    for name in ('closed_before_approach','shortened_host','shortened_prior','wrong_finger',
                 'host_transfer','other_transfer','late_left','identity_swap','prior_onset'):
        a,b=deepcopy(p),deepcopy(q)
        old,new=[index(z['actions'],action) for z in (a,b)]
        before,after=[index(z['fingering']['assignments'],key) for z in (a,b)]
        cut=tick(a['structure'][i]['t'])
        upper=[k for k in old if k[1]==2 and k[0]<cut and k!=host]
        first=upper[0]
        last=max(k for k in old if k[1]==0)
        def setend(notes,assignments,k,end):
            notes[k]['end']=end/960
            assignments[k]['end']=end
        def transfer(k):
            r=after[k]
            t=r['tick']+30
            f=r['finger']
            r['transfer']=dict(start=t,end=t+20,fingers=[f,f+1 if f<5 else f-1])
        if name=='closed_before_approach':
            setend(old,before,host,cut-1)
        elif name=='shortened_host':
            setend(new,after,host,before[host]['end']-1)
        elif name=='shortened_prior':
            setend(new,after,first,before[first]['end']-1)
        elif name=='wrong_finger':
            after[first]['finger']=after[first]['finger']%5+1
        elif name=='host_transfer':
            transfer(host)
        elif name=='other_transfer':
            transfer(first)
        elif name=='late_left':
            assert last[0]>cut
            setend(new,after,last,before[last]['end']-1)
        elif name=='identity_swap':
            other=next(k for k in upper if k[2]!=first[2])
            new[other]['m'],new[first]['m']=new[first]['m'],new[other]['m']
            after[other]['pitch'],after[first]['pitch']=after[first]['pitch'],after[other]['pitch']
        elif name=='prior_onset':
            new[first]['on']=(first[0]+1)/960
            after[first]['tick']+=1
        failures={}
        for f in (locked,native):
            try:
                f(a,b,i)
            except ValueError as exc:
                failures[f.__name__]=str(exc)
            else:
                raise AssertionError((name,f.__name__,'accepted'))
        result[name]=failures
    return result


def midi(piece):
    import reader,keyaudit,legacy06,substitution15
    data=reader.verified38(piece)
    raw=keyaudit.decode(data)
    legacy06._check(piece,data,piece['mr06']['exercise'],{})
    assert substitution15.verify(*raw,piece['fingering']['assignments'])
    assert raw[2]==960
    return data,raw


def guard(saved):
    import keyaudit
    idx=saved['index']
    p,q=(read(v,idx) for v in ('38','39'))
    data,old=midi(p)
    actual,new=midi(q)
    assert t.sha(data)==saved['midi'] and new[1:]==old[1:]
    for k in ('instrument','bass','bpm','meter','registration','key','seed','expanded',
              'tuning','time_signature'):
        assert p[k]==q[k],(idx,k)
    hz,other=[r['temperament']['target_hz'] for r in (p,q)]
    assert dict(p['temperament'],target_hz=other)==q['temperament']
    assert all(hz[k]==other[k] for k in hz.keys()&other.keys())
    assert set(hz)=={m for x,y,m,h in old[0]} and set(other)=={m for x,y,m,h in new[0]}
    for k in ('omit','school','style','florid'):
        assert p['round024'][k]==q['round024'][k],(idx,k)
    ids=[r['slot'] for r in saved['slots']]
    before,after=(t.joins(z,ids) for z in (p,q))
    assert [r['errors'] for r in before]==[r['errors'] for r in saved['slots']]
    failed=[j['slot'] for j in before if j['errors']]
    i=failed[0]-1
    cut=tick(p['structure'][i]['t'])
    assert p['trajectory'][:i]==q['trajectory'][:i]
    assert all(x['mpb']==y['mpb'] for x,y in zip(p['trajectory'],q['trajectory'],strict=True))
    plan=q['round024']['ground28']
    hold=plan.get('continued39')
    result=dict(index=idx,failed=failed,joins=len(ids),cut=cut,continued=bool(hold),
                old=t.sha(data),new=t.sha(actual))
    assert plan['selected']==bool(hold)
    earlier=[n for n in p['fingering']['assignments'] if n['track']!=2 or n['tick']<cut]
    result['transfers']=sum('transfer' in n for n in earlier)
    if not hold:
        assert data==actual and before==after
        assert {k for k in q if p[k]!=q[k]}=={'round024'}
        assert {k for k in q['round024'] if p['round024'][k]!=q['round024'][k]}=={'model','evidence'}
        return result
    assert all(not r['errors'] and not r['detected'] for r in after)
    assert plan['source']==saved['midi'] and plan['start']==cut
    assert hold==locked(p,q,i)==native(p,q,i)
    label=hold['tick'],2,hold['pitch']
    def protected(raw):
        notes=[(x,h,m,y) for x,y,m,h in raw[0] if x<cut or h!=2]
        s={(x,h,m):y for x,h,m,y in notes}
        assert len(s)==len(notes)
        return s
    a,b=map(protected,(old,new))
    assert a[label]==hold['original']
    a[label]=hold['end']
    assert a==b and len(a)==plan['pinned']
    omitted=set(plan['suppressed'])|set(q['round024']['omit'])
    assert not any(n['hand']=='R' and n['i'] in omitted and n['kind'] not in ('place','resolution','spread')
                   for n in q['actions'])
    suffix=lambda z:{(x,m,y) for x,y,m,h in z[0] if x>=cut and h==2}
    now=keyaudit.clock(old[1])
    result.update(hold=hold,old_ms_to_join=round((now(hold['join'])-now(hold['original']))/960000,3),
        extra_ms=round((now(hold['end'])-now(hold['original']))/960000,3),left=sum(k[1]!=2 for k in a),
        earlier_right=sum(k[1]==2 for k in a),
        suffix_removed=len(suffix(old)-suffix(new)),suffix_added=len(suffix(new)-suffix(old)),
        changes=[j for j,(x,y) in enumerate(zip(p['structure'],q['structure'],strict=True)) if x!=y],
        suppressed=sorted(omitted))
    bad=challenge(p,q,i,label)
    assert reader_stable(p,q,data,actual)
    (OUT/f'challenge-{idx}.json').write_bytes(t.encoded(bad))
    return dict(result,declined_tests=len(bad))


def reader_stable(p,q,data,actual):
    import reader
    return reader.verified38(p)==data and reader.verified39(q)==actual


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    enter()
    rows=[]
    for _,r in t.jobs():
        row=guard(r)
        rows.append(row)
        print(row['index'],row['continued'],row.get('declined_tests',0))
    changes=[r for r in rows if r['continued']]
    total={k:sum(r[k] for r in changes) for k in ('left','earlier_right','transfers','declined_tests')}
    total.update(sources=len(rows),joins=sum(r['joins'] for r in rows),corrected=len(changes),
                 transfers_in_declines=sum(r['transfers'] for r in rows if not r['continued']),
                 faults_before=sum(len(r['failed']) for r in rows),
                 faults_after=sum(len(r['failed']) for r in rows if not r['continued']))
    print(total)
    report=dict(control=t.PLAYER.name,candidate=PLAYER.name,summary=total,
                files={f.name:t.sha(f.read_bytes()) for f in (*HERE.glob('*.py'),t.HERE/'trace39.py')},
                challenges=Counter(t.sha((OUT/f"challenge-{r['index']}.json").read_bytes()) for r in changes),
                cases=rows)
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()
