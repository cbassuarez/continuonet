"""Aggregate timing of key motions crossing verified ACoRD bass attacks."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
from statistics import mean
from itertools import combinations
from bisect import bisect_left,bisect_right
import json,sys,os
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
sys.path.insert(0,str(ROOT/'player'))
import acord14
PINS={'local/work/aligned.json':'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
      'local/rhythm/micro-05/performance/cells.jsonl':'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
      'player/acord14.py':'77cce827eb21fa147496907bc4bd00a5547ee4ea09c643ce6782420d3e722b45'}
def digest(p):return sha256(p.read_bytes()).hexdigest()
def us(t):return round(t*1e6)
def linked(a,b):return acord14._linked(*[(p,t/1e6,(e-t)/1e6) for p,t,e in (a,b)])

def movements(notes,old,new,start,stop,bass_end):
    """notes = (pitch, attack time, release time), integer microseconds relative to join.
    Anchor keys are excluded already. Previous and next limits are inclusive.
    """
    high=max(48,max(old,new)+3)
    highnotes=[r for r in notes if r[0]>=high]
    hits=[r for r in highnotes if start<=r[1]<=stop]
    before={p:(p,t,e) for p,t,e in hits if t<0}
    after={}
    for p,t,e in hits:
        if t>=0:after.setdefault(p,(p,t,e))
    carried={p for p,t,e in highnotes if t<=-32000 and e>=32000}
    header=min((a for p,a,e in after.values()),default=None)
    def support(t,used):
        other={p for p,a,e in highnotes if a<=t and e>=t+32000 and p not in used}
        return dict(upper=len(other),bass=bass_end>=t+32000,other_carry=bool(carried-used),
            support=(len(other)>=2 and bass_end>=t+32000))
    def chord(item,limit):
        return any(n!=item and abs(n[1]-item[1])<limit for n in highnotes)
    def entry(a,b,c=None):
        pair=c if c else b
        t=b[1] if b[1]>=0 else c[1]
        used={a[0],b[0]}
        prior=a if b[1]>=0 else b
        return dict(order=(t,-a[1],a[0]),lead=t-prior[2],gap=pair[1]-a[2],start=a[1],
                    offset=t,header=header,after_header=t-header,finish=pair[1],
                    on_to_on=pair[1]-a[1],principal=pair[1]-pair[2],
                    at=support(t,used),returned=support(pair[1],used))
    buckets=defaultdict(list)
    for p in sorted(before.keys()&after.keys()):
        a,c=before[p],after[p]
        if c[1]-a[2]<8000:continue
        if c[1]<=240000:
            info=entry(a,c)
            buckets['repeat'].append(info)
            if (50000<=c[1]-a[1]<=450000 and c[1]-a[2]<=120000 and
                    min(a[2]-a[1],c[2]-c[1])>=20000):
                buckets['quick'].append(info)
                key='together' if chord(a,32000) and chord(c,32000) else 'exposed'
                buckets[key].append(info)
        # Return A is the first new strike of that key. Last old A and first new A
        # forbid a skipped principal, even where a longer trill crosses the bass.
        if c[1]-a[1]>450000:continue
        middle=[n for n in hits if a[1]<n[1]<c[1]]
        for b in middle:
            if abs(b[0]-p) not in (1,2) or max(b[1]-a[1],c[1]-b[1])>255000:continue
            if not linked(a,b) or not linked(b,c):continue
            if sum(n[0]==b[0] for n in middle)!=1:continue
            lo,hi=sorted([p,b[0]])
            if any(lo<k<hi and t<c[1] and e>a[1] for k,t,e in highnotes):continue
            info=entry(a,b,c)
            info['aux_offset']=b[1]
            info['attack_to_aux']=b[1]-a[1]
            info['aux_to_return']=c[1]-b[1]
            buckets['loose'].append(info)
            if chord(b,33000):continue
            buckets['neighbor'].append(info)
            buckets['before' if b[1]<0 else 'after'].append(info)
    return dict(held=bool(carried),fresh=header is not None and header<=240000,
          header=header,coincide=sum(1 for r in after.values() if r[1]<=240000)>=2,
          groups={k:min(items,key=lambda v:v['order']) for k,items in buckets.items()})

def read():
    for name,h in PINS.items():assert digest(ROOT/name)==h
    data=json.loads((ROOT/'local/work/aligned.json').read_bytes())
    cells=defaultdict(dict)
    for r in map(json.loads,(ROOT/'local/rhythm/micro-05/performance/cells.jsonl').read_bytes().splitlines()):
        tag=r['work'],r['player'],r['take']
        assert r['position'] not in cells[tag]
        cells[tag][r['position']]=r
    totals=Counter()
    rows=[]
    for take in data:
        w,m,k=tag=take['piece'],take['player'],take['take']
        groups=take['groups']
        raw=sorted({tuple(x) for g in groups for x in g['notes']},key=lambda n:(n[1],n[0]))
        totals['keys']+=len(raw)
        present=cells[tag]
        anchors=set()
        for i,r in present.items():
            totals['source_intervals']+=1
            assert groups[i]['id']==r['score_id'] and groups[i]['t']==r['on'] and groups[i+1]['t']==r['end']
            a,b=r['anchors']
            assert raw[a][:2]==(r['bass'],r['on']) and raw[b][:2]==(r['bass']+r['bass_motion'],r['end'])
            anchors.update([a,b])
        keys=[(p,us(t),us(t+d)) for j,(p,t,d) in enumerate(raw) if j not in anchors]
        starts=[n[1] for n in keys]
        for i,r in sorted(present.items()):
            h=present.get(i+1)
            last=i+2==len(groups)
            if not last and not h:
                totals['no_following_interval']+=1
                continue
            new=r['bass']+r['bass_motion']
            t=us(r['end'])
            a,b=r['anchors']
            assert new==raw[b][0]
            stop=450000
            if not last:
                assert h['anchors'][0]==b and h['on']==r['end'] and h['bass']==new
                assert (h['quarter_offset']==0)==h['downbeat']
                stop=min(stop,us(h['seconds'])-61000)
                if stop<0:totals['short_next']+=1
            # Include any earlier hold, even if it started before the preceding bass.
            i0=bisect_right(starts,t+max(stop,0)+33000)
            lower=min(us(r['on'])-33000,t-483000)
            notes=[(p,a-t,e-t) for p,a,e in keys[:i0] if e>=lower]
            row=movements(notes,r['bass'],new,us(r['on'])-t,stop,us(raw[b][2]))
            seam='terminal' if last else ('bar' if h['downbeat'] else 'inside')
            motion=abs(r['bass_motion'])
            crossed=bool(h and not h['downbeat'] and h['bar']!=r['bar'])
            if not last and h['downbeat']:assert h['bar']!=r['bar']
            row.update(tag=tag,site=(w,i+1),w=w,m=m,manual=r['source']!='auto',seam=seam,
                       cross=crossed,change=motion>0,match=(tag,r['written'],h['written'] if h else None,
                       bisect_left([0,2,4,7],motion)))
            rows.append(row)
            totals[seam]+=1
            totals['inside_after_tied_bar']+=int(crossed)
    assert len(data)==len(cells)==175 and totals['keys']==66967 and totals['source_intervals']==16122
    assert totals['terminal']==162
    return rows,totals

GROUPS=('repeat','quick','together','exposed','loose','neighbor','before','after')
def stats(rows):
    out=dict(n=len(rows),held=sum(r['held'] for r in rows),fresh=sum(r['fresh'] for r in rows),
             people=len({r['m'] for r in rows}),sites=len({r['site'] for r in rows}))
    for k in GROUPS:
        subset=[r for r in rows if k in r['groups']]
        out[k]=len(subset)
    return out

def quant(values):
    if len(values)<3:return None
    return [round(float(x)/1e3,2) for x in np.quantile(values,[.25,.5,.75])]

def timetables(rows):
    result={}
    for k in GROUPS:
        subset=[r for r in rows if k in r['groups']]
        taken=[r['groups'][k] for r in subset]
        timing={}
        for key in ('start','header','offset','after_header','lead','gap','finish','on_to_on','aux_offset','attack_to_aux','aux_to_return'):
            if taken and key in taken[0]:timing[key]=quant([v[key] for v in taken])
        result[k]=dict(n=len(subset),sites=len({r['site'] for r in subset}),people=len({r['m'] for r in subset}),
            works=len({r['w'] for r in subset}),other_carry=sum(v['at']['other_carry'] for v in taken),
            bass=sum(v['at']['bass'] for v in taken),at_least_one=sum(v['at']['upper']>=1 for v in taken),
            supported=sum(v['at']['support'] for v in taken),after_return=sum(v['returned']['support'] for v in taken),
            no_carry_supported=sum(v['at']['support'] and not v['at']['other_carry'] for v in taken),
            lead_negative=sum(v['lead']<0 for v in taken),ms=timing)
    return result

def paired(rows):
    cells=defaultdict(lambda:defaultdict(list))
    for r in rows:
        cells[r['match']][r['seam']].append(r)
    keep=[x for x in cells.values() if x['bar'] and x['inside']]
    report=dict(strata=len(keep),bar=sum(len(x['bar']) for x in keep),inside=sum(len(x['inside']) for x in keep))
    for group in ('quick','exposed','repeat','neighbor'):
        rates={}
        for seam in ('bar','inside'):
            musicians=defaultdict(list)
            for c in keep:
                rows=c[seam]
                musicians[rows[0]['w'],rows[0]['m']].append(mean(group in r['groups'] for r in rows))
            works=defaultdict(list)
            for (w,m),values in musicians.items():works[w].append(mean(values))
            rates[seam]={w:mean(values) for w,values in works.items()}
        diff={w:round(v-rates['inside'][w],6) for w,v in rates['bar'].items()}
        report[group]=dict(rates={k:round(mean(v.values()),6) if v else None for k,v in rates.items()},diff=diff)
    return report

def main():
    rows,totals=read()
    tables={}
    for key,use in [('all',lambda r:True),('train',lambda r:r['w']<=3),('manual',lambda r:r['manual']),
                    ('automatic',lambda r:not r['manual']),*[(str(i),lambda r,i=i:r['w']==i) for i in range(1,6)]]:
        sample=[r for r in rows if use(r)]
        tables[key]={}
        for seam in ('bar','inside'):
            for change in (True,False):
                tables[key][seam+('_change' if change else '_same')]=stats([r for r in sample if r['seam']==seam and r['change']==change])
        tables[key]['terminal']=stats([r for r in sample if r['seam']=='terminal'])
    print(totals)
    for key in ('all','train','4','5'):print(key,tables[key])
    eligible=[r for r in rows if r['seam']!='terminal' and r['change']]
    groups={'bar':[r for r in eligible if r['seam']=='bar'],'inside':[r for r in eligible if r['seam']=='inside'],
            'terminal':[r for r in rows if r['seam']=='terminal']}
    clocks={k:timetables(v) for k,v in groups.items()}
    matched=paired(eligible)
    print('matched',matched)
    report=dict(source=totals,counts=tables,timing=clocks,matched=matched,
                inside_with_no_prior_bar=stats([r for r in groups['inside'] if not r['cross']]),
                pins={**PINS,**{str(p.relative_to(ROOT)):digest(p) for p in [D/'PLAN.md',D/'measure.py']}})
    (D/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':main()
