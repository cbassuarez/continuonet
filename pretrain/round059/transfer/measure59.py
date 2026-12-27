"""Recount title contrasts from played pitches, times, hands and written duties."""
import json,sys,gzip
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import play59 as p
BODY=24*960
END=27*960
HANDS={'R':(2,),'L':(0,1),'bass':(0,)}
def read(name):
    path=p.OUT/(Path(name).name+'.json.gz')
    r=json.loads(gzip.decompress(path.read_bytes()))
    assert r['panel']==p.LOCK and r['script']==p.digest(p.D/'play59.py')
    if r['player']==p.BASE:assert r['archive']==p.SEAL
    for i,((j,job,cfg),row) in enumerate(zip(p.locked()[0],r['rows'],strict=True)):
        assert (i,j,job['line'],cfg)==(row['index'],row['job'],row['line'],row['cfg'])
    return r
def keys(r,hand):
    return [n for n in r['notes'] if n[3] in HANDS[hand]]
def duty(notes,a,b):
    end=a
    count=0
    for t,u,*_ in sorted(notes):
        v=min(u,b)
        count+=max(0,v-max(t,end))
        end=max(end,v)
    return count
def interior(r):
    offsets=(960,1920) if r['cfg']['meter']=='3/4' else (1440,)
    return [bar*2880+off for bar in range(8) for off in offsets]
def pulsed(notes,t):
    near=lambda x:abs(x-t)*750<=60*960
    exact=sorted(m for a,b,m,_ in notes if a==t)
    crossing=sorted(m for a,b,m,_ in notes if a<t<b)
    return dict(state='attack' if exact else 'held' if crossing else 'empty',exact=exact,crossing=crossing,
        nearby=sorted([a,m] for a,b,m,_ in notes if near(a)),
        lift=sorted([b,m] for a,b,m,_ in notes if near(b)))
def count(rows):
    out=Counter()
    for r in rows:
        out.update(requests=1)
        if r['state']!='played':out[r['state']]+=1;continue
        out.update(played=1,issues=len(r['faults']),marks=len(r['marks']),real=len(r['real']),prior=len(r['prior']),
                   joins=len(r['joins']),supported=sum(min(x['support'])>=80 for x in r['joins']))
    return out
def stats(rows):
    by={}
    for r in rows:
        if r['state']!='played':continue
        title=r['cfg']['style']
        fresh={t for t,u,m,h in keys(r,'bass')}
        for hand in ('R','L'):
            notes=keys(r,hand)
            bag=by.setdefault(title,{}).setdefault(hand,{})
            for a,b,where in [(0,BODY,'body'),(BODY,END,'final')]:
                counter=bag.setdefault(where,Counter())
                counter.update(appeared=duty(notes,a,b),ticks=b-a,keys=sum(a<=t<b for t,u,m,h in notes),
                     starts=len({t for t,u,m,h in notes if a<=t<b}),lifts=sum(a<u<=b for t,u,m,h in notes))
            for tick in interior(r):
                v=pulsed(notes,tick)
                for label in ('all','bass_change' if tick in fresh else 'no_bass_change'):
                    c=bag.setdefault(label,Counter())
                    c.update(pulses=1,attacks=len(v['exact']),near=int(bool(v['nearby'])),near_keys=len(v['nearby']),
                             lifts=int(bool(v['lift'])),lift_keys=len(v['lift']),crossed=int(bool(v['crossing'])),
                             crossed_keys=len(v['crossing']))
                    c[v['state']]+=1
    return by
def compare(a,b):
    result=dict(left=a['index'],right=b['index'],line=a['line'],inst=a['cfg']['instrument'],meter=a['cfg']['meter'])
    if a['state']!='played' or b['state']!='played':
        return dict(result,skipped=[a['state'],b['state']])
    assert a['cfg']==dict(b['cfg'],style=a['cfg']['style'])
    for key in ('midi','clock','registration','hands','notes','voicings','prior','real','protected','joins'):
        result[key]=a[key]!=b[key]
    result.update(lost_motion=sum(v not in b['real'] for v in a['real']),
                  lost_prior=sum(v not in b['prior'] for v in a['prior']),weak=0)
    if len(a['joins'])==len(b['joins']):
        result['weak']=sum(y<min(x,80) for u,v in zip(a['joins'],b['joins']) for x,y in zip(u['support'],v['support']))
    for hand in HANDS:
        old,new=keys(a,hand),keys(b,hand)
        def diff(f):return len({f(*v) for v in old}^{f(*v) for v in new})
        result[hand+'_ticks']=diff(lambda t,u,m,h:t)
        result[hand+'_attacks']=diff(lambda t,u,m,h:(t,m,h))
        result[hand+'_lifts']=diff(lambda t,u,m,h:(u,m,h))
        result[hand+'_notes']=old!=new
        rows=lambda r:[n for n in r['hands'] if n['track'] in HANDS[hand]]
        result[hand+'_fingers']=rows(a)!=rows(b)
        for label,i,j in [('body',0,BODY),('terminal',BODY,END)]:
            window=lambda seq:sorted([max(i,t),min(j,u),m,h] for t,u,m,h in seq if t<j and u>i)
            result[hand+'_'+label]=window(old)!=window(new)
            result[hand+'_'+label+'_duty']=duty(old,i,j)!=duty(new,i,j)
        series=[(pulsed(old,t),pulsed(new,t)) for t in interior(a)]
        for k in ('state','exact','nearby','lift','crossing'):
            result[hand+'_pulse_'+k]=sum(u[k]!=v[k] for u,v in series)
    return result
def contrasts(ab):
    result=[compare(a,b) for a,b in ab]
    totals=Counter()
    for v in result:
        totals['planned']+=1
        if 'skipped' in v:totals['skipped']+=1;continue
        totals['pairs']+=1
        for k,n in v.items():
            if type(n) is bool:totals[k]+=n
            elif type(n) is int and k not in ('left','right','line'):
                totals[k]+=int(n!=0)
                totals[k+'_sum']+=n
    return dict(totals=totals,rows=result)
def write(path,v):
    data=p.encode(v)+b'\n'
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
def main(name):
    bank=read(name)
    rows=bank['rows']
    titles=contrasts(zip(rows[::2],rows[1::2],strict=True))
    detail=[]
    for row in rows:
        info={k:v for k,v in row.items() if k not in ('notes','hands','clock','cfg','voicings','finish')}
        info.update(style=row['cfg']['style'],meter=row['cfg']['meter'],instrument=row['cfg']['instrument'])
        if row['state']=='played':
            info.update({k:p.fp(row[k]) for k in ('notes','hands','clock')})
            info['pulses']={h:[''.join(dict(attack='A',held='H',empty='-')[pulsed(keys(row,h),t)['state']]
                            for t in interior(row))][0] for h in ('R','L')}
        detail.append(info)
    out=dict(panel=p.LOCK,archive=bank['archive'],player=bank['player'],method=p.digest(p.D/'measure59.py'),
             capture=bank['script'],summary=count(rows),titles=titles,stats=stats(rows),records=detail)
    if bank['player']!=p.BASE:
        out['baseline']=contrasts(zip(read(p.BASE)['rows'],rows,strict=True))
        print('Against baseline',out['baseline']['totals'])
    write(p.D/(bank['player']+'.json'),out)
    print(out['summary'],titles['totals'])
    for title,v in out['stats'].items():
        print(title,v['R']['all'],v['R']['body'])
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else p.BASE)
