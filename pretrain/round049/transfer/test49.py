"""Independent measurement from assigned, MIDI-verified contacts, not the stroke observer."""
from collections import Counter
from pathlib import Path
import csv,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read49 import ARCHIVES, FROZEN, DATA, HERE, LOCAL, jobs, encode, sha, check
sys.path.insert(0,str(HERE.parents[1]/'round048/transfer'))
from test48 import evidence
import audit
import numpy as np

CANDIDATE='round049/player-cc01b511a8f3'
PIN='4c25f98e68dcea8541d39d945cd259208ad9d27f935394ccc6cc0ce3a63f098a'
CONTROL='6c67a4e076ca71844611d74ff44c34100738ae04ec8a3c539ea461179c693f00'
REF=next(iter(ARCHIVES))
LAW='round048/roll/roll48.json'
ATOMS=json.loads(check(HERE.parents[1]/LAW,json.loads((HERE/'frozen.json').read_bytes())['sources'][LAW]))['atoms']
TOUCH=LOCAL/REF/'r025/opening/touch25.json'
WIDTH=json.loads(TOUCH.read_bytes())['width']


def read(name,pin):
    raw=(DATA/(Path(name).name+'.json')).read_bytes()
    payload=json.loads(raw)
    assert payload['archive']==pin and payload['driver']==sha((HERE/'read49.py').read_bytes()) and payload['frozen']==FROZEN
    return payload['records'],sha(raw)


def gaps(seed,event,mode):
    if mode=='even':return dict(width=WIDTH,ratio=.5,cell=None)
    draw=float(np.random.default_rng([seed,event,49051]).random())
    mass=0.
    for k,(p,w,s) in enumerate(ATOMS):
        mass+=p
        if draw<mass:return dict(width=w,ratio=s,cell=k,draw=draw)
    raise AssertionError


def measure(j,d,plain,trial,event,mode):
    change=trial['log']['change']
    lo,hi,bass=d['bounds'][event]
    assert lo==change['cut'] and event==change['slot'] and not change['future_refingered']
    def grip(p):
        return sorted([n for n in p['rows'] if n['track'] and n['tick']<hi and n['end']>lo],key=lambda n:n['pitch'])
    a,b=grip(plain),grip(trial)
    ms=lambda x,y:audit.length(plain['tempo'],x,y)
    keys=[n['pitch'] for n in a]
    old=[n['tick'] for n in a]
    new=[n['tick'] for n in b]
    offsets=[ms(lo,k) for k in new]
    shifts=[ms(x,y) for x,y in zip(old,new)]
    gap=[ms(x,y) for x,y in zip(new,new[1:])]
    span=sum(gap)
    old_order=sorted(zip(old,keys))
    start,pitch=zip(*old_order)
    before=ms(start[0],start[-1])
    prior='compact' if before<48 else 'up' if (list(pitch)==keys and min(ms(x,y) for x,y in zip(start,start[1:]))>=8) else 'other'
    common=ms(new[-1],min(x['end'] for x in b))
    law=gaps(j['cfg']['seed'],event,mode)
    target=[law['width']*1000*r for r in (law['ratio'],1-law['ratio'])]
    errors=[abs(x-y) for x,y in zip(gap,target)]
    def contacts(p):
        return [(m,a,z,k) for i,m,a,z,h,k in p['actual'] if h=='R' and i==event]
    unornamented=all(k in ('place','spread') for m,a,z,k in contacts(plain)) and len(contacts(plain))==3
    fresh=all(r['track']==2 and r['hand']=='R' and lo<=r['tick']<r['end']<=hi for r in a+b)
    protected=set(plain['protected']) | set(plain['omit']) | {t for c in d['approaches'] for t in (c,c+1)}
    checks=dict(fresh=fresh and len(a)==len(b)==len(set(keys))==3,plain=unornamented and
             plain['lines'][event]['action']=='base' and not plain['lines'][event].get('prior'),
             allowed=event not in protected and j['cfg']['instrument']=='harpsichord',initial=old[0]==new[0]==min(old),
             same_assignment=all(dict(x,tick=y['tick'])==y for x,y in zip(a,b)),
             prior=prior!='other' and keys[0]>=max(48,bass+3) and keys[-1]-keys[0]<=12 and ms(lo,hi)>=450
               and before+32<=ms(start[0],min(n['end'] for n in a)) and ms(lo,start[-1])<=240,
             shift=max(map(abs,shifts))>=35,overlap=common>=32,spacing=min(gap)>=8 and offsets[-1]<=240,
             fitted=max(errors)<=2 and abs(span-sum(target))<=2,draw=law==change['observed']['law'])
    return dict(event=event,keys=keys,checks=checks,cell=law['cell'],draw=law.get('draw'),prior=prior,original_ms=round(before,3),
        onset_ms=[round(x,3) for x in offsets],span_ms=round(span,3),gap_ms=[round(x,3) for x in gap],
        share=round(gap[0]/span,5),max_error_ms=round(max(errors),3),max_shift_ms=round(max(map(abs,shifts)),3),common_ms=round(common,3))


def compare(i,j,d,p,entry):
    request=entry['stroke']
    kind=entry['kind']
    q=entry['value']
    row=dict(index=i,instrument=j['cfg']['instrument'],degree=j['degree'],kind=kind,mode=request['mode'],
            requested=request.get('event'),status=q['status'],midi=q.get('midi'),reference=p.get('midi'),ok=False)
    if 'rows' not in q or 'rows' not in p:
        return dict(row,error=q.get('reason',p.get('reason')))
    played=q['status']=='explicit'
    event=q['log']['change']['event'] if played else None
    if played:row['motion']=measure(j,d,p,q,event,request['mode'])
    a,marks,joins=evidence(p,j,d)
    b,marks1,joins1=evidence(q,j,d)
    def norm(piece):
        lo,hi=(d['bounds'][event][:2] if played else (-1,-1))
        rows=[dict(r,tick=None) if r['track']==2 and lo<=r['tick']<hi else r for r in piece['rows']]
        return sorted(map(encode,rows))
    def actions(piece):
        return sorted(encode([i,m,None if h=='R' and i==event else t,u,h,k]) for i,m,t,u,h,k in piece['actual'])
    def rest(piece):return [v for k,v in enumerate(piece['lines_sha']) if k!=event]
    def bass(piece):return [r for r in piece['rows'] if r['hand']=='L']
    checks=dict(scheduled=q['judge']=='accepted' and b['physical'] and b['complete']==b['opportunities'],
        reference=q['log']['reference']==p['midi'],clock=p['tempo']==q['tempo'],registration=p['registration']==q['registration'],
        assignment=norm(p)==norm(q),bass=bass(p)==bass(q),actions=actions(p)==actions(q),other_lines=rest(p)==rest(q),
        marks=marks==marks1,joins=joins==joins1,metadata=all(v==q['meta'][k] for k,v in p['meta'].items() if k!='voicelines'),
        source_unchanged=played or (q['midi']==p['midi'] and q['rows']==p['rows'] and q['ledger']==p['ledger']),
        control=not played or kind in ('main','repeat') and p['midi']!=q['midi'])
    if played:checks.update(row['motion']['checks'])
    reasons=Counter(x['reason'] for x in q['log']['declines'])
    return dict(row,ok=bool(all(checks.values())),checks=checks,failures=[k for k,v in checks.items() if not v],
                reasons=dict(reasons),judge=q['judge'],complete=b['complete'],support80=b['support80'])


def summary(rows):
    turns=[x['motion'] for x in rows if x.get('motion')]
    return dict(requests=len(rows),played=len(turns),statuses=Counter(x['status'] for x in rows),passed=sum(x['ok'] for x in rows),
           identical_idle=sum(x.get('checks',{}).get('source_unchanged',False) for x in rows if 'motion' not in x),
           rejected_slots=sum((Counter(x.get('reasons',{})) for x in rows),Counter()),
           complete=sum(x.get('complete',0) for x in rows),support80=sum(x.get('support80',0) for x in rows),
           cell_counts=Counter(str(x['cell']) for x in turns),spans_ms=sorted(x['span_ms'] for x in turns),
           gaps_ms=sorted(x['gap_ms'] for x in turns),max_error_ms=max((x['max_error_ms'] for x in turns),default=None))


def main():
    controls=json.loads(check(HERE/'controls.json',CONTROL))
    base,reference=read(REF,ARCHIVES[REF])
    raw,candidate=read(CANDIDATE,PIN)
    assert controls['source']==reference and controls['method']==sha((HERE/'controls49.py').read_bytes())
    out=dict(plan=FROZEN,controls=CONTROL,baseline=ARCHIVES[REF],candidate=PIN,reference_records=reference,
             candidate_records=candidate,method=sha(Path(__file__).read_bytes()),capture=sha((HERE/'read49.py').read_bytes()),
             ordinary_changes=[],inconsistent_replays=[],matches=[])
    out["strict_right_exceptions"]=[]
    details=[]
    ordinary=Counter()
    for (i,j,d),x,z in zip(jobs(),base,raw,strict=True):
        p=z['plain']
        assert i==x['index']==z['index']
        if x['plain']!=p:out['ordinary_changes'].append(i)
        if 'rows' in p:
            counts,marks,_=evidence(p,j,d)
            ordinary.update(counts)
            for issue in marks['misses']:
                k=issue['tick']
                m=issue['mark'][-1]
                starts=[r for r in p['actual'] if r[1]==m and r[2]==k]
                out['strict_right_exceptions'].append(dict(index=i,**issue,actual=starts))
        pair={}
        seen={}
        expected=[('main',None)]+[(r['kind'],r['event']) for r in controls['controls'] if r['index']==i]
        if i in (0,2,16,18):expected.append(('repeat',None))
        assert [(r['kind'],r['stroke'].get('event'),r['stroke']['mode']) for r in z['requests']]==[
            (kind,event,mode) for kind,event in expected for mode in ('rise','even')]
        for entry in z['requests']:
            row=compare(i,j,d,p,entry)
            mode=row['mode']
            if row['kind']=='main':
                pair[mode]=row
                seen[mode]=entry['value']
            if row['kind']=='repeat' and seen[mode]!=entry['value']:out['inconsistent_replays'].append([i,mode])
            details.append(row)
        r,e=pair['rise'].get('motion'),pair['even'].get('motion')
        if r or e:
            same=bool(r and e and r['event']==e['event'])
            y=dict(index=i,rise=r,even=e,same_site=same)
            if same:
                delta=[round(a-b,3) for a,b in zip(r['onset_ms'],e['onset_ms'])]
                y.update(delta_ms=delta,max_delta_ms=max(map(abs,delta)))
            out['matches'].append(y)
    out.update(ordinary=dict(ordinary),violations=[r for r in details if not r['ok']])
    for mode in ('rise','even'):
        rows=[r for r in details if r['mode']==mode]
        out[mode]={k:summary([r for r in rows if r['kind']==k]) for k in ('main','repeat','approach','arrival','held','ornament')}
        out[mode]['organ']=summary([r for r in rows if r['kind']=='main' and r['instrument']=='organ'])
    out['calls']=len(details)
    (DATA/'pairs.json').write_bytes(encode(details))
    (HERE/'results.json').write_text(json.dumps(out,indent=1)+'\n')
    with (HERE/'cases.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('index instrument kind mode requested status event cell span_ms gap1_ms gap2_ms checks complete support80 baseline_sha request_sha'.split())
        for r in details:
            m=r.get('motion',{})
            w.writerow([r['index'],r['instrument'],r['kind'],r['mode'],r['requested'],r['status'],m.get('event'),
               m.get('cell'),m.get('span_ms'),*m.get('gap_ms',[None,None]),'pass' if r['ok'] else r.get('failures','error'),
               r.get('complete'),r.get('support80'),r['reference'],r['midi']])
    print('ordinary',ordinary,out['ordinary_changes'],'replay',out['inconsistent_replays'],'calls',out['calls'])
    for mode in ('rise','even'):
        x=out[mode]['main']
        print(mode,x['statuses'],x['passed'],x['cell_counts'],x['spans_ms'],x['max_error_ms'])
    print('exceptions',[(r['index'],r.get('failures',r.get('error'))) for r in out['violations']])
    print('matches',[(r['index'],r.get('max_delta_ms')) for r in out['matches']])


if __name__=='__main__':main()
