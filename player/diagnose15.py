"""Mechanism tests on V14. Replace one decision by fall-through while
retaining all random streams. Every comparison is on played MIDI."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,os,math
import assess14,assess10,ear13,play,voice14,inflect13,fingers15,keyaudit
PROMPTS=assess10.PROMPTS
def fifths(p):
    # Five attacks in a metrical window have five spacings including
    # the final distance to the boundary. A bound landing belongs to
    # the next window. Our separate regularity screen uses four IOIs.
    counts=Counter();examples=[]
    for i,(s,r) in enumerate(zip(p['structure'],p['voicelines'])):
        if 'keys' not in r:continue
        t=round(s['t']*960);end=round((s['t']+s['d'])*960)
        ticks=r['onsets'];ps=r['keys'];bind=r['action']=='bind'
        kind=r['type']
        if len(ps)==5:
            counts['five_pitch']+=1
            counts['five_pitch_'+kind]+=1
            g=[v-u for u,v in zip(ticks,ticks[1:])]
            if max(g)<=min(g)*1.35:counts['four_similar_IOIs']+=1
        if len(ps)-int(bind)!=5:continue
        counts['five_in_slot']+=1
        start=max(t,t+round(r.get('pickup',0)*960))
        W=end-start;A=[x-start for x in ticks[:5]]+[W]
        gaps=[v-u for u,v in zip(A,A[1:])]
        err=max(abs(a/W-j*.2)for j,a in enumerate(A))
        approx=err<=.06 and min(gaps)>=.115*W and max(gaps)<=.29*W
        counts['five_even']+=approx
        counts['five_even_'+kind]+=approx
        if approx:examples.append((i,kind,ps,gaps,r.get('score',{}).get('written_ticks'),s['d']))
    return counts,examples
def metrics(p):
    data=assess10.encode(p)
    notes,tm,q=keyaudit.decode(data)
    a=ear13.analyze(data)['summary']
    d=Counter({k:a['ear_'+k] for k in ['right','scales','scale_long','scale_land','turns','alternations','suffixes']})
    for row in p['voicelines']:
        d[row.get('entry14','skip')]+=1
        d['attempted']+=int('variants'in row)
        d['divided']+=int(row.get('type')=='diminution')
        d['motion']+=int('keys' in row)
        d['planned_scale']+=int(row.get('scalar_span',0)>=4)
        if row.get('type')=='diminution' and row.get('scalar_span',0)>=4:d['div_scales']+=1
    f,x=fifths(p);d.update(f)
    witness=fingers15.solve(notes,tm,q)
    d['unfingerable']+=int(not witness['passed'])
    return d,x
def one(args):
    name,seed=args;cfg=dict(PROMPTS[name],seed=seed)
    v=voice14.Player.decide14
    stats={};mism=Counter();examples=[]
    try:
        for mode in ['v13','v14','no_plain','no_opening','bypass_both','old_time']:
            def choose(self,i,head,base,x):
                k,p=v(self,i,head,base,x)
                if head==1 and (mode=='bypass_both' or mode=='no_plain' and k==1 or mode=='no_opening' and k==2):k=0
                return k,p
            voice14.Player.decide14=choose
            p=play.perform(**cfg,right='inflected' if mode=='v13' else 'practice',rh_options=dict(without_time=True) if mode=='old_time' else {})
            d,x=metrics(p)
            stats[mode]=d
            if mode=='v13':ref=p
            if mode=='v14':
                examples=x
                for a,b in zip(ref['voicelines'],p['voicelines']):
                    if a.get('scalar_span',0)>=4 and b.get('scalar_span',0)<4:mism[b.get('entry14','skip')]+=1
                    if a.get('scalar_span',0)<4 and b.get('scalar_span',0)>=4:mism['gained']+=1
    finally:voice14.Player.decide14=v
    return dict(name=name,seed=seed,stats=stats,lost=mism,fifths=examples)
def main():
    jobs=[(k,seed)for seed in range(418201,418216) for k in PROMPTS]
    totals=defaultdict(Counter);d=Counter();rows=[]
    with ProcessPoolExecutor(int(os.environ.get('WORKERS','4'))) as pool:
        for r in pool.map(one,jobs):
            for k,v in r['stats'].items():totals[k].update(v)
            d.update(r['lost']);rows.append(r)
            if len(rows)%15==0:print(len(rows),flush=True)
    print(d)
    for k,v in totals.items():print(k,v)
    Path('results/diagnose15.json').write_text(json.dumps(dict(totals=totals,lost=d,records=rows),indent=1))
if __name__=='__main__':main()
