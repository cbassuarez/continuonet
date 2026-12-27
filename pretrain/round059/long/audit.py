"""Independent physical-clock and emitted-note comparisons for the prior readings."""
from pathlib import Path
from statistics import median
from collections import Counter
import json,sys,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
import long59 as p
D=p.D
def read(name):
    b=gzip.decompress((p.OUT/(name+'.json.gz')).read_bytes())
    bank=json.loads(b)
    assert bank['panel']==p.PANEL and bank['player']==name and bank['method']==p.sha((D/'long59.py').read_bytes())
    assert bank['plan']==p.sha((D/'PLAN.md').read_bytes())
    if name==p.BASE:assert bank['seal']==p.SEAL
    assert [(r['i'],r['arm']) for r in bank['rows']]==[(i,k) for i,k,c in p.jobs()]
    return bank,p.sha(b)
def clock(r):
    parts=r['tempo']
    assert parts[0][0]==0
    bounds=parts[1:]+[(10**9,0)]
    def ms(a,b):
        if a>b:return -ms(b,a)
        return sum(max(0,min(t,b)-max(l,a))*mpb for (l,mpb),(t,_) in zip(parts,bounds))/960000
    return ms
def start(s):return round(960*s['t'])
def stop(s):return round(960*(s['t']+s['d']))
def hits(ns,s):
    return [(t,u,m) for t,u,m,h in ns if h==2 and start(s)<=t<stop(s)]
def simultaneous(ns,s,held,ms):
    a,b=start(s),stop(s)
    on,off=held
    edges=sorted({a,b}|{v for t,u,m,h in ns for v in (t,u) if a<v<b})
    intervals=[]
    for i,j in zip(edges,edges[1:]):
        if not on<=i<off:continue
        keys=[(m,h) for t,u,m,h in ns if t<=i<u]
        if (s['b'],0) in keys and sorted(m for m,h in keys if h==2)==s['voicing']:
            if intervals and intervals[-1][1]==i:intervals[-1][1]=j
            else:intervals.append([i,j])
    return max([0]+[ms(i,j) for i,j in intervals])
def delta(before,r):
    if 'error' in before or 'error' in r:return dict(skipped=1)
    ns=p.keys(r['rows']);old=p.keys(before['rows'])
    hits={(t,m) for t,u,m,h in ns if h==2}
    missing=[(t,m) for t,m in before['prior'] if (t,m) not in hits]
    def low(seq):return [(t,m) for t,u,m,h in seq if h==0]
    def lh(seq):return [(t,u,m,h) for t,u,m,h in seq if h!=2]
    lost=[]
    for i,(q,a,b) in before['support'].items():
        v=r['support'].get(i)
        if not v or v[0]!=q or v[1]<min(80,a) or v[2]<min(80,b):lost.append(i)
    return dict(midi=before['raw']!=r['raw'],hands=before['rows']!=r['rows'],tempo=before['tempo']!=r['tempo'],
        bass=before['bass']!=r['bass'] or low(ns)!=low(old),left=lh(ns)!=lh(old),
        registration=before['registration']!=r['registration'],lost_motion=sum(m not in r['real'] for m in before['real']),
        lost_prior=len(missing),lost_support=len(lost))
def stats(seq):
    return [round(v,3) for v in (min(seq),median(seq),max(seq))] if seq else []
def spread(g):
    return max([0]+[max(s)-min(s) for s in (g[::2],g[1::2]) if len(s)>1])
def elapsed(ms,s):
    return [ms(x,y) for x,y in zip(s,s[1:])]
def oldgrid(seq,s,ms):
    def grid(rate):
        a,b=start(s),stop(s)
        n=round(s['d']*rate)
        return [a+round((j+(.055 if j%2 else 0))*(b-a)/n) for j in range(n)]
    return min(sum(min(abs(ms(t,q)) for q in grid(k)) for t in seq) for k in (4,6,8))/len(seq)
def audit(r,b):
    ns=p.keys(r['rows'])
    ms=clock(r)
    facts=dict(issues=r['issues'].copy(),marks=len(r['real']),priors=len(r['prior']),joins=len(r['support']))
    def need(ok,why):
        if not ok:facts['issues'].append(why)
    for ix,(quality,a,b0) in r['support'].items():
        l,v=r['slots'][int(ix):int(ix)+2]
        t0=start(v)
        cross=[(t,u) for t,u,m,h in ns if h==2 and t<t0<u and m in l['voicing'] and m in v['voicing'] and m%12==v['b']%12]
        need(len(cross)==1,'missing seventh')
        if cross:
            assert [simultaneous(ns,x,cross[0],ms) for x in (l,v)]==[a,b0]
        need(any(h==2 and t<stop(v) and u>t0 and (m-v['b'])%12==(4 if quality=='V' else 3) for t,u,m,h in ns),'missing third')
    for i,j,_,_,x,y in r['real']:
        at=start(r['slots'][j])
        need(any((m,u,h)==(x,at,2) for t,u,m,h in ns) and any((m,t,h)==(y,at,2) for t,u,m,h in ns),'false motion')
    diff=delta(b,r)
    facts['plain']=diff
    for k in ('bass','registration','lost_motion','lost_support'):
        need(not diff.get(k),'plain '+k)
    tr=r['trace']; status=tr.get('status','none')
    if status!='played':need(not diff['midi'] and not diff['hands'],'changed nonperformance')
    if tr.get('reference'):need(tr['reference']==b['raw'],'wrong reference')
    roll=tr.get('roll')
    ending=tr.get('ending')
    link=tr.get('link')
    need(bool(roll or ending or link)==(status=='played'),'wrong status')
    seq=[];cells=[];seams=[];errs=[];seen=[];repeat=[]
    for s,v in zip(r['slots'],r['lines'],strict=True):
        f=v.get('flow54')
        if not f:continue
        rows=hits(ns,s)
        need([(t,m) for t,u,m in rows]==list(zip(f['times'],f['pitches'])),'unheard flow')
        need(set(s['voicing'])<={m for _,_,m in rows},'missing grip')
        need(all(m%12 in s['pcs'] or t==(f.get('outgoing') or {}).get('left') for t,u,m in rows),'off harmony')
        need(f['from_pitch']==(seq[-1][2] if seq else None),'from pitch')
        if not f.get('outgoing'):
            cycle=f['cycle']
            need([m for t,u,m in rows]==[cycle[j%len(cycle)] for j in range(len(rows))],'cycle')
        seen.append(s['event'])
        attack=[t for t,u,m in rows]
        if seq:
            at=start(s)
            t,u,m=seq[-1];a,_,n=rows[0]
            seam=dict(offset=ms(at,a),gap=ms(t,a),rest=ms(u,a))
            if f.get('incoming'):
                cross=f['incoming'];kind=cross['kind']
                need(t<at<a and n==cross['m'] and t==cross['left'],'missing seam')
                if kind=='repeat':
                    need(m==n and u<at and ms(u,a)>=49,'repeat reset');repeat.append(t)
                else:need(at<u<a and abs(m-n) in (1,2) and seq[-2][2]==n,'neighbor contact')
                seam['kind']=kind
            seams.append(seam)
        cells.append(elapsed(ms,attack))
        errs.append(oldgrid(attack,s,ms))
        seq.extend(rows)
    if roll:
        need(seen==list(range(roll['event'],roll['event']+roll['count'])),'missing flow span')
        need([s['kind'] for s in seams if 'kind' in s]==([roll['bridge']] if roll.get('bridge') else []),'bridge')
        need([t for (t,u,m),(a,b0,n) in zip(seq,seq[1:]) if m==n]==repeat,'unexpected repeat')
        gaps=elapsed(ms,[t for t,u,m in seq])
        need(min(gaps)>=77 and max(gaps)<=236,'interruption')
        facts['flow']=dict(mode=roll['mode'],n=len(seq),gaps=gaps,cell_variation=[spread(g) for g in cells],
                           grid_error=errs,seams=seams,counts=[len(c)+1 for c in cells])
    else:need(not seq,'undeclared flow')
    if ending:
        s=r['slots'][-1];e=r['lines'][-1]['ending54']
        mode=ending['mode']
        played=hits(ns,s);a=start(s)
        on=e['times'];settle=on[-1]
        held=[(u,m,h) for t,u,m,h in ns if t<=settle<u]
        need(set(s['voicing'])<={m for u,m,h in held if h==2} and (s['b'],0) in {(m,h) for u,m,h in held},'lost ring')
        ring=ms(settle,min(u for u,m,h in held if h==0 or h==2 and m in s['voicing']))
        need(ring>=150,'short ring')
        need([(t,m) for t,u,m in played if t>=on[0]]==list(zip(on,e['pitches'])),'ending rows')
        if not roll and not link:
            prefix=lambda piece:[n for n in piece['rows'] if n['track']!=2 or n['tick']<a]
            need(prefix(r)==prefix(b) and r['tempo']==b['tempo'],'ending changed prefix')
        if mode!='spread':
            need(sorted((t,m) for t,u,m in e['original'])==[(t,m) for t,u,m in played if t<on[0]],'changed landing')
            need(e['pitches'][-1]==e['principal'] and abs(e['principal']-e['aux']) in (1,2),'no return')
        gaps=elapsed(ms,on)
        n=0
        if mode in ('flourish','combined'):
            for k,m in enumerate(reversed(e['pitches'])):
                if m!=(e['aux'] if k%2 else e['principal']):break
                n+=1
            need(n>=4,'no shake')
        facts['end']=dict(mode=mode,gaps=gaps,ring=ring,shake=gaps[-n+1:] if n else [],lead=ms(a,on[0]))
    return facts
def measured(bank):
    facts=[];base={}
    for r in bank['rows']:
        arm=r['arm'];i=r['i']
        if arm=='plain':base[i]=r
        if 'error' in r:
            facts.append(dict(i=i,arm=arm,status='error',issues=[r['reason']]))
            continue
        q=audit(r,base[i])
        tr=r['trace']
        facts.append(dict(i=i,arm=arm,status=tr.get('status','none'),reasons=tr.get('attempts',[]),
                          notes=len(r['rows']),midi=r['raw'],hands=p.fp(r['rows']),**q))
    return facts
def aggregate(rows):
    flows=[q['flow'] for q in rows if 'flow' in q]
    ends=[q['end'] for q in rows if 'end' in q]
    cells=[v for f in flows for v in f['cell_variation']]
    seams=[s for f in flows for s in f['seams']]
    shakes=[e['shake'] for e in ends if e['shake']]
    return dict(requests=len(rows),status=Counter(q['status'] for q in rows),
        issues=sum(bool(q['issues']) for q in rows),
        marks=sum(q.get('marks',0) for q in rows),joins=sum(q.get('joins',0) for q in rows),
        prior=sum(q.get('priors',0) for q in rows),
        paired=sum((Counter(q.get('plain',{})) for q in rows),Counter()),
        flow=Counter(f['mode'] for f in flows),ending=Counter(e['mode'] for e in ends),
        strikes=sum(f['n'] for f in flows),gap_ms=stats([x for f in flows for x in f['gaps']]),
        median_per_reading=stats([median(f['gaps']) for f in flows]),
        cell_count=len(cells),cell_varied=sum(v>5 for v in cells),
        same_parity_variation=stats(cells),error_ms=stats([v for f in flows for v in f['grid_error']]),
        seams=len(seams),delay_ms=stats([s['offset'] for s in seams]),delayed=sum(s['offset']>0 for s in seams),
        seam_ms=stats([s['gap'] for s in seams]),seam_rest_ms=stats([s['rest'] for s in seams]),
        shake_count=len(shakes),shake_ms=stats([g for s in shakes for g in s]),
        shake_inner_ms=stats([g for s in shakes for g in s[1:-1]]),
        shake_varied=sum(spread(s)>5 for s in shakes),ring_ms=stats([e['ring'] for e in ends]))
def summarize(q):
    row={k:v for k,v in q.items() if k not in ('end','flow','plain')}
    if 'flow' in q:
        f=q['flow']
        row['flow']=dict(mode=f['mode'],n=f['n'],counts=f['counts'],gaps=stats(f['gaps']),
            seams=f['seams'],cell_variation=f['cell_variation'],grid_error=f['grid_error'])
    if 'end' in q:
        e=q['end']
        row['end']=dict(mode=e['mode'],lead=e['lead'],ring=e['ring'],gaps=stats(e['gaps']),shake=stats(e['shake']))
    row['vs_plain']={k:v for k,v in q.get('plain',{}).items() if v}
    return row
def both(before,after,rows,old):
    totals=Counter()
    cases={}
    for a,b,q,e in zip(before['rows'],after['rows'],rows,old,strict=True):
        d=delta(a,b)
        if b['arm']=='plain':totals.update({'plain_'+k:v for k,v in d.items()})
        totals.update(d)
        before_ok=e['status']=='played';after_ok=q['status']=='played'
        counts=cases.setdefault(q['arm'],dict(gained=[],lost=[],kept=[],different=[],count_changed=[],faster=[]))
        if before_ok and not after_ok:counts['lost'].append(b['i'])
        if after_ok and not before_ok:counts['gained'].append(b['i'])
        changed={k:v for k,v in d.items() if v}
        if before_ok and after_ok:
            counts['kept'].append(b['i'])
            if d['midi']:counts['different'].append(b['i'])
            if 'flow' in e and 'flow' in q:
                if e['flow']['n']!=q['flow']['n']:counts['count_changed'].append(b['i'])
                if median(e['flow']['gaps'])>median(q['flow']['gaps']):counts['faster'].append(b['i'])
        q['vs_old']=changed
    return dict(totals=totals,changes=cases)
def report(name):
    bank,digest=read(name);rows=measured(bank)
    info=dict(seal=bank['seal'],raw=digest,plan=bank['plan'],method=bank['method'],panel=bank['panel'],
              overall=aggregate(rows),arms={k:aggregate([q for q in rows if q['arm']==k]) for k,_ in p.options()})
    if name!=p.BASE:
        old=read(p.BASE)[0]
        info['comparison']=both(old,bank,rows,measured(old))
    info['rows']=[summarize(q) for q in rows]
    dest=D/(name+'.json')
    data=json.dumps(info,sort_keys=True,allow_nan=False,separators=(',',':')).encode()+b'\n'
    if dest.exists():assert dest.read_bytes()==data
    else:dest.write_bytes(data)
    print(json.dumps(info['overall'],indent=2))
    print('issues',[(q['i'],q['arm'],q['issues']) for q in rows if q['issues']])
    if name!=p.BASE:
        print('totals',info['comparison']['totals'])
        for k,v in info['comparison']['changes'].items():
            print(k,'gained',v['gained'],'lost',v['lost'],'kept',len(v['kept']),'faster',len(v['faster']))
        print('losses',[(q['i'],q['arm'],q['vs_old']) for q in rows if any(q['vs_old'].get(k) for k in ('lost_motion','lost_support'))])
if __name__=='__main__':report(Path(sys.argv[1]).name if len(sys.argv)>1 else p.BASE)
