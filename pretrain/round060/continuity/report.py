"""R060 alternate sweeps. Sealed analysis and held-player comparison."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from acoustic import *
ARMS={'central':(.47,.5),'strict':(.47,.22),'loose':(.39,.5),'strong':(.55,.5)}
def keep(v):
    n=v['n']
    return v['attacks']>=.85*n and v['attacks']>v['shifted'] and v['rank2']>=.7*n and not v['extra']
def overlap(q,o):
    return max(0,min(q['stop'],o['stop'])-max(q['start'],o['start']))/max(q['stop']-q['start'],o['stop']-o['start'])
def metrics(x,seq,cells,mask):
    c=corroborate(x,seq,mask)
    out=assess(seq,cells,c)
    t=c['times']
    g=[b-a for a,b in zip(t,t[1:])]
    valley=[]
    for a,d in zip(t,g):
        med=st.median(g)
        if round(1000*d)<1.5*out['median'] or round(1000*d)-out['median']<30:continue
        k=round(a*R)
        def level(z):return float(np.sqrt(np.mean(z*z))+1e-9)
        avg=level(x[k:k+round(.024*R)])
        mid=x[round((a+.2*d)*R):round((a+.8*d)*R)]
        trough=min(map(level,np.lib.stride_tricks.sliding_window_view(mid,round(.016*R))[::32]))
        valley.append(round(20*float(np.log10(trough/avg)),1))
    out['valley_db']=round(st.median(valley),2) if valley else None
    out['plausible']=keep(out)
    return out
def summary(rows):
    good=[v for v in rows if keep(v)]
    return dict(screened=len(rows),n=len(good),runs9=sum(v['n']>=9 for v in good),
        high=sum(v['confident'] for v in good),attacks=sum(v['n'] for v in good),
        works=len(set(v['id'] for v in good)),aligned=sum(v['attacks'] for v in rows),
        displaced=sum(v['shifted'] for v in rows),onsets=sum(v['n'] for v in rows),
        long_gaps=sum(v['lengthened'] for v in good),long_at_turn=sum(v['turn_long'] for v in good),
        directions=collections.Counter(v['direction'] for v in good),
        median_ms=st.median(v['median'] for v in good) if good else None)
def report(part):
    arms={arm:[] for arm in ARMS};catalog=[]
    for ident,item,info,source in inputs(part):
        clips={k:list(runs(info['events'],*params)) for k,params in ARMS.items()}
        catalog.append(dict(id=ident,sha256=item['sha256'],work=item['work'],composer=item['composer'],
                    license=item['license'],url=item['url'],seconds=round(info['seconds'],2),
                    peaks=digest(V/'corpus14/peaks'/(ident+'.json'))))
        if not any(clips.values()):continue
        x=samples(source)
        assert abs(len(x)/R-info['seconds'])<.01
        mask=masks(info['offset'])
        loc={a:[dict(id=ident,**metrics(x,s,c,mask)) for s,c in clips[a]] for a in ARMS}
        for a,rows in loc.items():
            for q in rows:
                stable=any(overlap(q,o)>=.70 for arm in ('loose','strong') if arm!=a for o in loc[arm])
                q['stable']=stable
                q['confident']=bool(keep(q) and q['attacks']==q['n'] and q['rank2']>=.80*q['n'] and
                        q['high_rivals']<=.22*q['n'] and stable)
            arms[a].extend(rows)
    summary_rows={a:summary(rows) for a,rows in arms.items()}
    return dict(performer=PARTS[part][1],summary=summary_rows,catalog=catalog,
                results={a:[v for v in rows if keep(v) or a=='central'] for a,rows in arms.items()})
def write(path,content):
    text=json.dumps(content,indent=1,default=lambda v:v.item(),allow_nan=False)+'\n'
    if path.exists():assert path.read_text()==text
    else:path.write_text(text)
if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    part=sys.argv[1]
    lock={f:digest(D/f) for f in ('PLAN.md','LOCK.md','screen.py','acoustic.py','report.py')}
    if part=='train':write(D/'locked.json',lock)
    assert lock==json.loads((D/'locked.json').read_bytes())
    data=report(part)
    write(D/(part+'.json'),dict(lock=digest(D/'locked.json'),**data))
    print(data['summary'])
    for r in data['results']['central']:
        if r['plausible']:print(r)
