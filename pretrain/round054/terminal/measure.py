"""Aggregate final-bass contact measurements. Never retain individual notes or trajectories."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys,os
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'pretrain/microrhythm'))
import pair_scan as scan
from pair_scan import align
import corpus
AZ=ROOT/'local/work/acord.zip'
ALIGN=ROOT/'local/work/aligned.json'

def quantiles(v):
    if not v:return None
    return [round(float(x),1) for x in np.quantile(v,[.25,.5,.75])]

def patterns(notes,triad):
    """Avoid treating file order within a chord as an ornament."""
    times=[a for p,a,e in notes]
    valid=[e-a>=18 and (i==0 or a-times[i-1]>=8) and
           (i+1==len(times) or times[i+1]-a>=8) for i,(p,a,e) in enumerate(notes)]
    out={'return':[],'figure':[]}
    for name,n in [('return',3),('figure',4)]:
        for i in range(len(notes)-n+1):
            group=notes[i:i+n]
            if not all(valid[i:i+n]):continue
            p,t,_=zip(*group)
            if any(y-x>300 for x,y in zip(t,t[1:])):continue
            if name=='return':
                match=p[0]==p[2] and abs(p[1]-p[0]) in (1,2)
            else:
                match=(sum(abs(y-x) in (1,2) for x,y in zip(p,p[1:]))>=2 and
                       any(q%12 not in triad for q in p))
            if match:out[name].append((t[0],t[-1]))
    return out

def terminal(notes,j,triad,anticipation=60):
    b,t,d=notes[j]
    # Work in microsecond-resolution recorded time, reported as milliseconds.
    contacts=[(p,round(1e3*(a-t),3),round(1e3*(a+u-t),3)) for p,a,u in notes]
    hi=max(48,b+3)
    anchor=round(d*1e3,3)
    upper=[v for v in contacts if v[0]>=hi and v[1]>=-anticipation]
    lower=[v for i,v in enumerate(contacts) if v[0]<hi and v[1]>=0 and i!=j]
    all_held=[(p,a,e) for p,a,e in contacts if e>0]
    last=max(a for p,a,e in contacts)
    end=max(e for p,a,e in contacts)
    aft=[a for p,a,e in upper if a>240]
    hits=[a for p,a,e in upper]
    common=min((e for p,a,e in upper),default=0)-max(hits,default=0)
    width=max(hits)-min(hits) if hits else 0
    repeated=[a for i,(p,a,e) in enumerate(upper) if any(q==p for q,_,_ in upper[:i])]
    chordal=all(p%12 in triad for p,a,e in upper)
    # Also track extended one-stack entries independent of chord quality.
    gathered=len(upper)>=2 and not repeated and common>=32
    pat=patterns(upper,triad)
    activity=bool(pat['return'] or pat['figure'])
    if not upper:label='no_upper'
    elif gathered and chordal:label='spread' if width>=48 else 'compact'
    elif activity:label='pattern'
    elif repeated:label='restrike'
    elif gathered:label='other_stack'
    else:label='other'
    pitches=[p for p,a,e in upper]
    single=label=='spread'
    ordered=single and all(y-x>=8 for x,y in zip(hits,hits[1:]))
    up=ordered and pitches==sorted(pitches)
    down=ordered and pitches==sorted(pitches,reverse=True)
    three=(up and len(upper)==3 and pitches[-1]-pitches[0]<=12 and hits[0]>=0)
    occupied=any(p>=hi and a<0 and e>0 for p,a,e in all_held)
    # Intersect stable key intervals from the final key-down, regardless of first attack time.
    full=min(max((e for p,a,e in all_held if p%12==pc and a<=last),default=last) for pc in triad)-last
    full=max(0,min(full,anchor-last))
    r=dict(label=label,anchor=anchor,end=end,last=last,hold=end-last,full=full,
           strict_full=full>=32,carry=any(p>=hi and a< -anticipation and e>0 for p,a,e in all_held),
           bass_repeat=any(p==b and a>0 for p,a,e in lower),extra_below=bool(lower),
           unopposed=not any(p<b and abs(a)<=45 for p,a,e in contacts),
           ordered_up=up,ordered_down=down,post_up3=three,free_up3=three and not occupied,
           spread_contacts=len(upper) if single else None,
           regular_count=single and len(upper)==3,
           gap1=(hits[1]-hits[0]) if three else None,
           gap2=(hits[2]-hits[1]) if three else None,
           past_first=any(p>=hi and a<0 and e>hits[0] for p,a,e in all_held) if three else False,
           complete_late=single and bool(aft),
           other_stack_late=bool(aft) and label=='other_stack',
           repeated=bool(repeated),repeat_late=any(a>240 for a in repeated),
           n_upper=len(upper),n_late=len(aft),two_late=len(aft)>=2,
           after_bass_end=any(a>=anchor for a in hits),
           first_upper=min(hits) if hits else None,last_upper=max(hits) if hits else None,
           width=width if label=='spread' else None,first_late=min(aft) if aft else None,
           first_repeat=repeated[0] if repeated else None,
           late_nonstack=bool(aft) and not gathered,
           late_stack=bool(aft) and gathered,late_spread=bool(aft) and label=='spread',
           return_or_figure=activity,
           late_motion=any(y>240 for ranges in pat.values() for x,y in ranges),
           through500=any(y>500 for ranges in pat.values() for x,y in ranges),
           late_repeat_or_motion=any(a>240 for a in repeated) or
                                 any(y>240 for ranges in pat.values() for x,y in ranges),
           delayed_cluster=any(a>240 for p,a,e in lower),short_attack=any(e-a<18 for p,a,e in upper))
    for key,pairs in pat.items():
        r[key]=bool(pairs)
        r[key+'_late']=any(y>240 for x,y in pairs)
        r[key+'_start']=min((x for x,y in pairs),default=None)
        r[key+'_finish']=max((y for x,y in pairs),default=None)
    for m in (120,240,360,500):
        r['past'+str(m)]=any(a>m for a in hits)
    return r

def extract():
    assert scan.digest(AZ)==scan.ARCHIVE
    assert scan.digest(ALIGN)=='ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f'
    scores={w:corpus.prepare(s,corpus.SIG[w]) for w,s in corpus.scores(AZ).items()}
    original,raw,manual,full=align.readzip(AZ)
    assert len(raw)==175 and len(manual)==35
    attempts=Counter()
    misses=Counter()
    rows=[]
    relaxed=[]
    for data in json.loads(ALIGN.read_bytes()):
        w,m,k=tag=data['piece'],data['player'],data['take']
        attempts[w]+=1
        seq=scores[w]
        e=seq[-1]
        assert len(corpus.KEY[w].strip('m'))==1
        assert corpus.NAT[corpus.LET.index(corpus.KEY[w][0])]==e['b']%12
        assert (e['b']-seq[-2]['b'])%12==5 and seq[-2]['parts'][-1]['fam'] in ('53','7')
        assert e['family'] in ('_','53') and not e['multi']
        assert e['id'] in original[w] and original[w][e['id']][0]==e['b']
        triad=set(e['parts'][0]['tones'])
        assert len(triad)==3
        notes=raw[tag]
        ids,times=scan.verified(seq,data['groups'],notes)
        j=ids[-1]
        is_manual=tag in manual
        assert is_manual==(data['source']!='auto')
        if j is None:
            misses[w,'missing']+=1
            continue
        if sum(1 for p,a,d in notes if p==e['b'] and a==times[-1])!=1:
            misses[w,'ambiguous']+=1
            continue
        if is_manual:assert (e['id'],j) in manual[tag]
        assert notes[j][0]==e['b'] and notes[j][1]==times[-1]
        r=terminal(notes,j,triad)
        history=dict(scan.spans(seq,times))
        recent=[]
        for position in range(len(seq)-2,max(-1,len(seq)-8),-1):
            if position not in history:break
            start,stop,_,dur=history[position]
            recent.append(1000*(stop-start)/dur)
        pace=float(np.median(recent)) if recent else None
        planned=pace*e['d'] if pace else None
        r.update(w=w,m=m,take=k,manual=is_manual,plausible=len(seq)-2 in history,
                 prior_quarter_ms=pace,prior_n=len(recent),written_quarters=e['d'],planned_ms=planned,
                 normalized_span=r['last']/planned if planned else None,
                 normalized_width=r['width']/planned if planned and r['width'] is not None else None,
                 first_gap_share=r['gap1']/r['width'] if r['post_up3'] else None,
                 anchor_seconds=times[-1],approach_quarters=seq[-2]['d'],
                 prior_interval_ms=recent[0]*seq[-2]['d'] if recent else None,
                 terminal_manual_source=data['source'])
        rows.append(r)
        relaxed.append(dict(terminal(notes,j,triad,120),m=m,w=w,take=k))
    assert all(attempts[i]==35 for i in range(1,6))
    return rows,relaxed,{w:{'attempts':attempts[w],'missing':misses[w,'missing'],'ambiguous':misses[w,'ambiguous']}
                 for w in range(1,6)}

def table(rows):
    out=dict(n=len(rows),musicians=len(set(r['m'] for r in rows)),
             groups=Counter(r['label'] for r in rows),positive={},players={},quartile_ms={})
    if not rows:return out
    for field in rows[0]:
        if type(rows[0][field]) is bool:
            out['positive'][field]=sum(r[field] for r in rows)
            out['players'][field]=len({r['m'] for r in rows if r[field]})
    for field in ('anchor','end','last','hold','full','first_upper','last_upper','width',
                  'first_late','first_repeat','return_start','return_finish','figure_start','figure_finish'):
        values=[r[field] for r in rows if r[field] is not None]
        out['quartile_ms'][field]=quantiles(values)
    out['full_overlap_positives_ms']=quantiles([r['full'] for r in rows if r['strict_full']])
    out['last_late_ms']=quantiles([r['last_upper'] for r in rows if r['past240']])
    out['late_held_ms']=quantiles([r['hold'] for r in rows if r['past240']])
    out['spread_sizes']=Counter(r['spread_contacts'] for r in rows if r['spread_contacts'])
    out['placement']={}
    for selector in ('spread','complete_late','ordered_up','post_up3','free_up3','late_repeat_or_motion'):
        take=[r for r in rows if (r['label']=='spread' if selector=='spread' else r[selector])]
        if not take:continue
        timing={col:quantiles([r[col] for r in take]) for col in
                ('first_upper','last_upper','anchor','hold')}
        if selector!='late_repeat_or_motion':
            timing['width']=quantiles([r['width'] for r in take])
        if selector in ('post_up3','free_up3'):
            for col in ('gap1','gap2'):
                timing[col]=quantiles([r[col] for r in take])
            timing['first_gap_percent']=quantiles([100*r['gap1']/r['width'] for r in take])
            timing['last_onset_percent_bass']=quantiles([100*r['last_upper']/r['anchor'] for r in take])
        out['placement'][selector]=dict(n=len(take),musicians=len({r['m'] for r in take}),**timing)
    out['late_counts']=Counter(r['n_late'] for r in rows)
    out['upper_counts']=Counter(r['n_upper'] for r in rows)
    return out

def main():
    rows,relaxed,counts=extract()
    metrics={}
    for n in range(1,6):
        metrics[n]=table([r for r in rows if r['w']==n])
    metrics['all']=table(rows)
    metrics['anticipate120']=table(relaxed)
    metrics['manual']=table([r for r in rows if r['manual']])
    metrics['approach']=table([r for r in rows if r['plausible']])
    metrics['training']=table([r for r in rows if r['w']<=3])
    pairs={w:{(r['m'],r['take']) for r in rows if r['w']==w} for w in (4,5)}
    for w in pairs:
        metrics['matched'+str(w)]=table([r for r in rows if r['w']==w and (r['m'],r['take']) in pairs[9-w]])
    for key,report in metrics.items():
        pos=report['positive']
        print(key,report['n'],dict(report['groups']),
             {k:pos.get(k) for k in ['past240','past500','late_nonstack','repeated','return','figure','late_motion','bass_repeat']},
             'median ms',[report['quartile_ms'][k][1] for k in ('anchor','last','end','hold')])
    pins={str(p.relative_to(ROOT)):scan.digest(p) for p in (AZ,ALIGN,HERE/'PLAN.md',HERE/'measure.py',
        ROOT/'player/corpus.py',ROOT/'player/align.py',ROOT/'player/legacy/score.py',ROOT/'pretrain/microrhythm/pair_scan.py')}
    (HERE/'results.json').write_text(json.dumps(dict(pins=pins,anchors=counts,panels=metrics),
            indent=1,allow_nan=False)+'\n')

if __name__=='__main__':main()
