"""Audit the actual paired notes, including source changes on declined requests."""
from pathlib import Path
from collections import Counter
import sys,json,pickle,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c
D=c.D
sha=c.sha
def sweep(notes):
    """Read any consecutive three sweeps from the upper contacts, without relying on the log."""
    right=[r for r in notes if r[3]==2]
    found=[]
    for pos in range(len(right)-8):
        window=right[pos:pos+9]
        t,u,p,_=zip(*window)
        keys=sorted(set(p))
        if len(keys)!=3 or list(p)!=keys+keys[::-1]+keys:continue
        if any(a<t[0]<b for a,b,_,_ in right):continue
        if not all(t[j+2]<min(u[j:j+3]) for j in (0,3,6)):continue
        ms=lambda tick:tick*750/960
        gaps=[ms(t[j+3]-max(u[j:j+3])) for j in (0,3)]
        if min(gaps)>=70 and min(ms(y-x) for x,y in zip(t,t[1:]))>=30 and min(ms(y-x) for x,y in zip(t,u))>=60:
            found.append(dict(lifts=gaps,ticks=t,pitches=p))
    return found

def inspect(item):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r044 import back44
    from r024.strokes import strokes24
    p=item['p']
    cfg=item['cfg']
    raw=reader.verified56(p)
    doc=reader.performance(p)
    assert sha(raw)==item['midi']==doc['midi']
    n,tempo,ppq=dec=keyaudit.decode(raw)
    assert p['seed']==cfg['seed'] and p['instrument']==cfg['instrument'] and list(p['time_signature'])==list(map(int,cfg['meter'].split('/')))
    assert ppq==960 and all(v==750000 for _,v in tempo) and all(e['mpb']==750000 for e in p['trajectory'])
    rows=p['fingering']['assignments']
    assert c.ref.driver.check42.keys(rows)==n
    assert sorted((round(a['on']*960),round(a['end']*960),a['m'],0 if a['bass'] else 1 if a['hand']=='L' else 2) for a in p['actions'])==n
    assert sorted((a['start'],a['stop'],a['pitch'],a['track']) for a in doc['contacts'])==n
    assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert mr09.verify(p,dec)==p['mr09']['joined']
    summary=doc['summary']['physical']
    assert not summary['missing'] and not summary['unresolved_exact']
    j=join29.judge(p,{},None,None)
    assert j['after']['body']['physical']['rows']==rows and not j['edits'] and not j['pause_ms']
    required=join29.sevenths(p,None)
    join29.complete(p,required,rows)
    marks=sorted(back44.motions(p))
    assert all(back44.physical(p,m) for m in marks)
    binds=[]
    for i,line in enumerate(p['voicelines']):
        if line.get('prior'):
            k,m=line['prior']
            tick=round(960*p['structure'][i]['t'])
            assert p['structure'][i]['voicing'][k]==m and any(a==tick and x==m and h==2 for a,b,x,h in n)
            binds.append((i,k,m))
    joins=[]
    for i,r in required.items():
        a,b=p['structure'][i:i+2]
        mid=round(960*b['t'])
        held=[m for t,u,m,h in n if h==2 and t<mid<u and m in a['voicing'] and m in b['voicing'] and m%12==r['local_pc']]
        assert len(held)==1
        joins.append((i,r['degree'],held[0]))
    if 'stroke' in cfg:assert raw==strokes24.verify(p)
    return dict(midi=item['midi'],hands=c.ref.driver.fp(rows),contacts=len(n),sweeps=sweep(n),
                marks=marks,binds=binds,joins=joins,clock=c.ref.driver.fp(tempo)),rows,n

def audit(job,j,base):
    path=c.OUT/f'{j:02}.pkl.gz'
    q=pickle.loads(gzip.decompress(c.ref.checked(path,path.with_suffix('.sha').read_text())))
    assert q['job']==job and q['index']==j
    assert q['ordinary']['cfg']==job['whole'] and q['directed']['cfg']==dict(job['whole'],stroke=dict(mode='alternate'))
    a,x,ns=inspect(q['ordinary'])
    b,y,nt=inspect(q['directed'])
    assert all(a[k]==base[k] for k in ('midi','hands','clock')) and a['contacts']==base['events']
    p,r=q['ordinary']['p'],q['directed']['p']
    for key in ('bass','seed','instrument','meter','registration','structure','key'):assert p[key]==r[key],key
    for key in ('clock','marks','binds','joins'):assert a[key]==b[key],key
    assert [t for t in x if t['track']!=2]==[t for t in y if t['track']!=2]
    log=r['strokes24']
    assert log['mode']=='alternate' and log['requested'] is None
    assert log['status']=='declined' and not log['applied'] and b['midi']==log['reference']
    assert [v['slot'] for v in log['declines']]==list(range(len(p['structure'])))
    plain=p['round024'].get('performance54',{})
    final=round(960*p['structure'][-1]['t'])
    def prefix(rows):return [v for v in rows if v['tick']<final or v['track']!=2]
    assert prefix(x)==prefix(y)
    delta=None
    if a['midi']!=b['midi']:
        assert plain['ending']['mode']=='spread' and plain['status']=='played' and not plain['explicit']
        assert plain['reference']==log['reference']
        left,right=[[v for v in rows if v['track']==2 and v['tick']>=final] for rows in (x,y)]
        assert sorted((v['pitch'],v['end']) for v in left)==sorted((v['pitch'],v['end']) for v in right)
        delta=dict(original=left,directed=right)
    else:assert x==y and ns==nt
    return dict(index=j,meter=p['time_signature'],instrument=p['instrument'],ordinary=a,directed=b,
        shared_reference=log['reference']==a['midi'],first_vetoes=[v['reason'] for v in log['declines']],end_change=delta,
        removed=sorted(set(ns)-set(nt)),added=sorted(set(nt)-set(ns)))
def main():
    jobs,base=c.init()
    rows=[audit(job,j,base[j]) for j,job in enumerate(jobs)]
    totals=dict(pairs=len(rows),ordinary_sweeps=sum(len(r['ordinary']['sweeps']) for r in rows),
        directed_sweeps=sum(len(r['directed']['sweeps']) for r in rows),declines=len(rows),
        marks=sum(len(r['ordinary']['marks']) for r in rows),binds=sum(len(r['ordinary']['binds']) for r in rows),
        joins=sum(len(r['ordinary']['joins']) for r in rows),identical=sum(r['shared_reference'] for r in rows),
        lost_spread=[r['index'] for r in rows if r['end_change']],
        slots=Counter(v for r in rows for v in r['first_vetoes']))
    print(totals)
    c.ref.save(D/'results.json',dict(plan=c.PLAN,baseline=c.BASE,archive=c.ref.ZIP,panel_lock=c.ref.LOCK,
        code={f:sha((D/f).read_bytes()) for f in ('capture.py','verify.py')},totals=totals,rows=rows))
if __name__=='__main__':main()
