"""Paired test on the actual verified contacts from read47, isolated from the player."""
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read47 import ARCHIVES, FROZEN, DATA, HERE, jobs, encode, sha
import json,csv
import report46, audit


def evidence(p,j,d):
    assert p['status'] in ('ordinary','declined','explicit')
    assert sorted(map(int,p['by_join']))==d['approaches']
    assert sorted((r['tick'],r['pitch']) for r in p['rows'] if r['track']==0)==[(a,m) for a,b,m in d['bounds']]
    assert d['bounds']==[[round(x['t']*960),round((x['t']+x['d'])*960),x['b']] for x in p['structure']]
    assert all(0<=r['tick']<r['end']<=d['bounds'][-1][1] for r in p['rows'])
    marks=report46.prior_and_marks(p,d)
    joins=[audit.join(j,d,p,i) for i in d['approaches']]
    h=p['physical']
    return dict(played=int(p['status']=='explicit'),physical=int(not h['missing'] and not h['unresolved_exact']),
                judge=int(p['judge']=='accepted'),right=sum(r['track']==2 for r in p['rows']),
                complete=sum(x['ok'] for x in joins),held=sum(bool(x['held']) for x in joins),
                support80=sum(x['ms80'] for x in joins),opportunities=len(joins),marks=len(marks['marks']),
                binds=len(marks['binds']),outgoing=len(marks['outgoing']),unkept=len(marks['unkept']),
                losses=len(marks['misses']),transfers=h['transfers']),marks,joins


def turn(p,event,d):
    """Read from played contacts and independently measure separation and clearance."""
    t,x,m=d['bounds'][event]
    log=p['log']
    assert log['event']==event==log['requested']
    targets=[r for r in p['rows'] if r['hand']=='L' and t<=r['tick']<x]
    a,b,c=sorted(targets,key=audit.contact)
    assert [r['track'] for r in (a,b,c)]==[0,1,1] and a['tick']==t
    assert a['pitch']==c['pitch']==m and 1<=m-b['pitch']<=2
    assert a['finger']==c['finger']!=b['finger'] and c['end']<=x
    assert a['end']<b['tick'] and b['end']<c['tick']
    def ms(a,b):return audit.length(p['tempo'],a,b)
    lower=[r for r in p['rows'] if r['hand']=='L' and r['tick']<c['end'] and r['end']>t]
    assert len(lower)==3
    back=c['tick']
    upper=[r for r in p['rows'] if r['hand']=='R' and r['end']>t and r['tick']<c['end']
           and ms(back,r['tick'])<64]
    clearance=min((r['pitch']-m for r in upper),default=None)
    competing=sum(ms(t,r['tick'])>=59 for r in upper)
    collision=sum(r['tick']<back and r['end']>b['tick'] and (r['pitch']-b['pitch'])%12 in (1,11) for r in upper)
    tail=ms(back,c['end'])
    fraction=(c['end']-back)/(c['end']-t)
    safe=((clearance is None or clearance>=9) and not collision and not competing and
          tail>=309 and c['end']-back>=round(.55*(c['end']-t)))
    corrected=[r for r in p['rows'] if r not in targets]+[dict(a,end=c['end'])]
    return corrected,dict(pitches=[n['pitch'] for n in (a,b,c)],fingers=[n['finger'] for n in (a,b,c)],
            ticks=[t,c['end']],safe=safe,clearance=clearance,competing=competing,collision=collision,
            tail_ms=round(tail,2),fraction=round(fraction,4),reset_ms=[round(ms(x['end'],y['tick']),2)
            for x,y in [(a,b),(b,c)]])


def compare(i,j,d,base,trial,arm):
    event=j['event' if arm=='request' else 'control']
    kind='control' if arm=='control' else ('organ' if i>=40 else 'main')
    a,old,u=evidence(base,j,d)
    b,new,v=evidence(trial,j,d)
    log=trial['log']
    decision,=log['decisions']
    played=trial['status']=='explicit'
    restored,metrics=turn(trial,event,d) if played else (trial['rows'],{})
    raw=base['rows']
    prior=Counter(map(audit.contact,raw))
    post=Counter(map(audit.contact,restored))
    prior_rows=Counter(map(encode,raw))
    post_rows=Counter(map(encode,restored))
    outside=post_rows!=prior_rows
    rh=lambda rows:Counter(encode(r) for r in rows if r['hand']=='R')
    lh=lambda rows:Counter(encode(r) for r in rows if r['hand']=='L')
    meta=[k for k,x in base['meta'].items() if x!=trial['meta'][k]]
    losses={key:len(set(old[key])-set(new[key])) for key in ('marks','outgoing','binds')}
    losses.update({k:sum(bool(x[k]) and not y[k] for x,y in zip(u,v,strict=True)) for k in ('ok','held','ms80')})
    changes=dict(contacts=post!=prior,rows=outside,upper=rh(raw)!=rh(restored),lower=lh(raw)!=lh(restored),
            registration=trial['registration']!=base['registration'],tempo=trial['tempo']!=base['tempo'],
            metadata=bool(meta),reference=log['reference']!=base['midi'],midi_if_declined=not played and trial['midi']!=base['midi'])
    protected=not any(changes.values()) and not any(losses.values()) and b['judge'] and b['physical'] and b['complete']==b['opportunities']
    return dict(index=i,kind=kind,degree=j['degree'],event=event,stage=1+event//d['width'],
            status=trial['status'],reason=log.get('reason') or decision.get('reason'),judge=trial['judge'],
            before=a,after=b,changes=changes,losses=losses,meta=meta,removed=sum((prior-post).values()),
            added=sum((post-prior).values()),lost_rows=sum((prior_rows-post_rows).values()),
            isolated=bool(protected and (not played or (metrics['safe'] and trial['midi']!=base['midi']))),turn=metrics)


def group(rows):
    counts=lambda key:{s:sum(r[key][s] for r in rows) for s in rows[0][key]} if rows else {}
    return dict(n=len(rows),isolated=sum(r['isolated'] for r in rows),
        played=[r['index'] for r in rows if r['turn']],failures=[r['index'] for r in rows if not r['isolated']],
        judges=Counter(r['judge'] for r in rows),declines=Counter(r['reason'] for r in rows if not r['turn']),
        before=counts('before'),after=counts('after'),changed=counts('changes'),lost=counts('losses'),
        removed=sum(r['removed'] for r in rows),added=sum(r['added'] for r in rows),
        lost_rows=sum(r['lost_rows'] for r in rows),metadata=Counter(k for r in rows for k in r['meta']))


def inspect(name,archive):
    data=(DATA/(Path(name).name+'.json')).read_bytes()
    payload=json.loads(data)
    assert payload['frozen']==FROZEN and payload['archive']==archive
    assert payload['driver']==sha((HERE/'read47.py').read_bytes())
    raw=payload['records']
    out=[]
    for (i,j,d),r in zip(jobs(),raw,strict=True):
        assert r['index']==i and ('control' in r)==(j['control'] is not None)
        for k in ('request','control'):
            if k in r:out.append(compare(i,j,d,r['plain'],r[k],k))
    main=[r for r in out if r['kind']=='main']
    totals={k:group([r for r in out if r['kind']==k]) for k in ('main','control','organ')}
    totals['plays']=group([r for r in main if r['turn']])
    totals['refusals']=group([r for r in main if not r['turn']])
    totals['details']={s:{'played':sum(bool(r['turn']) for r in main if r[k]==s),
                 'isolated':sum(r['isolated'] for r in main if r[k]==s),
                 'total':sum(r[k]==s for r in main)}
                 for k,options in [('degree',('V','v','I')),('stage',(1,2))] for s in options}
    totals['witnesses']=[{k:r[k] for k in ('index','event','degree','turn','isolated')} for r in out if r['turn']]
    (DATA/(Path(name).name+'-pairs.json')).write_bytes(encode(out))
    with (HERE/(Path(name).name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('index kind site degree result reason judge isolated changed lost_contacts added_contacts lost_marks lost_binds lost_joins lost_ties lost_support80 plain_sha request_sha'.split())
        for r in out:
            item=raw[r['index']]
            q=item['control' if r['kind']=='control' else 'request']
            w.writerow([r['index'],r['kind'],r['event'],r['degree'],r['status'],r['reason'],r['judge'],int(r['isolated']),
                        ' '.join(k for k,v in r['changes'].items() if v),r['removed'],r['added'],
                        *[r['losses'][k] for k in ('marks','binds','ok','held','ms80')],item['plain']['midi'],q['midi']])
    return raw,dict(seal=archive,raw=sha(data),**totals)


if __name__=='__main__':
    output=dict(frozen=FROZEN,driver=sha((HERE/'read47.py').read_bytes()),analysis=sha(Path(__file__).read_bytes()))
    (a,output['R046']),(b,output['R047'])=[inspect(*item) for item in ARCHIVES.items()]
    output['ordinary_differences']={i:[k for k in x['plain'] if x['plain'][k]!=y['plain'][k]]
        for i,(x,y) in enumerate(zip(a,b,strict=True)) if x['plain']!=y['plain']}
    print(output['ordinary_differences'])
    for tag in ('R046','R047'):
        for k in ('main','control','organ','witnesses'):print(tag,k,output[tag][k])
    (HERE/'results.json').write_text(json.dumps(output,indent=1)+'\n')
