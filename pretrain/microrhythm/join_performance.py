"""Measured keyboard joins in ACoRD, a descriptive check for MR09.
From the checkout with its linked private ACoRD archive and pinned alignment use
.venv/bin/python -B pretrain/microrhythm/join_performance.py

No imported player cadence, hand, pitch direction, voice or ornament labels.
"""
from collections import Counter, defaultdict
from statistics import median, mean
from pathlib import Path
import json

from pair_scan import ROOT, ARCHIVE, SPLIT, align, scores, digest, verified, spans

ZIP = ROOT/'local/work/acord.zip'
LINK = ROOT/'local/work/aligned.json'
OUT = ROOT/'local/rhythm/micro-09/performance'
ALIGN_SHA = 'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f'
DEFINITION = dict(guard_s=[.120,.090], min_side_s=.400, minimum_contact_s=.018,
                  min_midi=48, hold_each_side_s=.060, sensitivity_guard_s=[.200,.120])
FLAGS = ('before','after','both','neither','before_only','after_only','late_before',
         'late_after','late_before_then_after','carry','boundary','carry_no_after',
         'step_before','step_after','step_both','after_strict','both_strict',
         'no_attack_500ms','no_attack_1000ms','early_fixed','middle_fixed','later_fixed',
         'near_both','late_both','both_halves_after')


def measure(keys, a, b, c):
    """Upper contacts [raw_index,key,down,up] with original key times in seconds."""
    old = [x for x in keys if a+.120 <= x[2] < b-.090]
    new = [x for x in keys if b+.120 <= x[2] < c-.090]
    carry = [x for x in keys if x[2] <= b-.060 and x[3] >= b+.060]
    near = [x for x in keys if b-.090 <= x[2] < b+.120]
    stricter = [any(lo+.200 <= t < hi-.120 for j,m,t,u in keys)
                for lo,hi in ((a,b),(b,c))]
    def step(notes):
        # Some staggered chord contacts and different voices can still pass.
        return any(1<=abs(k-m)<=2 and .045 <= t-s and -.085<=t-v<=.180
                   for _,m,t,u in notes for _,k,s,v in keys)
    def ms(x):
        return round(1000*x,3)
    i,j = bool(old),bool(new)
    late = any(x[2]>=(a+b)/2 for x in old)
    late_new = any(x[2]>=(b+c)/2 for x in new)
    near_before=any(x[2]>=b-.500 for x in old)
    near_after=any(x[2]<b+.500 for x in new)
    early_step, late_step = step(old), step(new)
    return dict(before=i,after=j,both=i and j,neither=not i and not j,
        before_only=i and not j, after_only=j and not i,
        late_before=late,late_after=late_new,late_both=late and late_new,
        both_halves_after=late_new and any(x[2]<(b+c)/2 for x in new),
        late_before_then_after=late and j,carry=bool(carry),boundary=bool(near),
        carry_no_after=bool(carry) and not j,step_before=early_step,step_after=late_step,
        step_both=early_step and late_step,after_strict=stricter[1],both_strict=all(stricter),
        no_attack_500ms=not any(x[2]<b+.500 for x in new) if c-b>=.590 else None,
        no_attack_1000ms=not any(x[2]<b+1 for x in new) if c-b>=1.090 else None,
        near_both=near_before and near_after if b-a>=.620 and c-b>=.590 else None,
        early_fixed=near_after if c-b>=1.090 else None,
        middle_fixed=any(b+.50<=x[2]<b+1 for x in new) if c-b>=1.090 else None,
        later_fixed=any(b+1<=x[2]<b+1.40 for x in new) if c-b>=1.490 else None,
        first_after_ms=ms(new[0][2]-b) if new else None,
        last_before_ms=ms(b-old[-1][2]) if old else None,
        before_ids=[x[0] for x in old],after_ids=[x[0] for x in new],
        carried_ids=[x[0] for x in carry],boundary_ids=[x[0] for x in near])


def collect(take,score,raw,rejected):
    ids,ts=verified(score,take['groups'],raw)
    valid=dict(spans(score,ts))
    anchors=set(ids)
    extras=[(idx,m,on,round(on+dur,6)) for idx,(m,on,dur) in enumerate(raw)
            if idx not in anchors and dur>=.018]
    for i,(old,new) in enumerate(zip(score,score[1:])):
        if old['on']+old['d']!=new['on']: continue
        jump=new['b']-old['b']
        if jump not in (5,-7): continue
        w=take['piece']
        end=i+2==len(score)
        kind='end' if end else ('rest' if new['on']+new['d']!=score[i+2]['on'] else 'through')
        def reject(reason):
            rejected[kind+'_'+reason]+=1
        reject('candidate')
        if i not in valid or (kind=='through' and i+1 not in valid):
            reject('missing_or_implausible')
            continue
        a,b=ts[i:i+2]
        nxt=None if end else ts[i+2]
        if kind=='rest' and (nxt is None or nxt<=b):
            reject('missing_after_rest')
            continue
        if kind=='through':
            c=nxt
        else:
            # A bass release is observable. No extrapolation to a nominal score end.
            c=round(b+raw[ids[i+1]][2],6)
            if nxt is not None: c=min(c,nxt)
        if any(m==new['b']-12 and a+.06<s<b-.10 and u>=b-.04 for j,m,s,u in extras):
            reject('prior_lower_octave')
            continue
        if min(b-a,c-b)<.400:
            reject('short')
            continue
        floor=max(48,old['b']+1,new['b']+1)
        keys=[x for x in extras if x[1]>=floor and x[2]<c-.09 and x[3]>a-.09]
        measures=measure(keys,a,b,c)
        reject('included')
        yield dict(work=w,player=take['player'],take=take['take'],split=SPLIT[w],
            alignment=take['source'],kind=kind,position=i+1,bar=new['m'],score_ids=[old['id'],new['id']],
            written=[old['d'],new['d']],figures=[old['figs'],new['figs']],
            multi=bool(len(old['figs'])>1 or len(new['figs'])>1),
            bass=[old['b'],new['b']],next_bass=None if end else score[i+2]['b'],
            bass_indices=ids[i:i+3],next_on=nxt,windows=[a,b,c],bass_key_s=raw[ids[i+1]][2],
            durations=[round(b-a,6),round(c-b,6)],floor=floor,keys=keys,**measures)


def summary(rows):
    # Equal positions; within each, equal players; within each, equal available takes.
    def weighted(key):
        groups=defaultdict(lambda:defaultdict(list))
        for r in rows:
            if r[key] is not None:
                groups[r['work'],r['position']][r['player']].append(int(r[key]))
        votes=[mean(mean(v) for v in players.values()) for players in groups.values()]
        return dict(count=sum(bool(r[key]) for r in rows),n=sum(r[key] is not None for r in rows),
                    positions=len(votes),rate=round(mean(votes),4) if votes else None)
    def timing(vals):
        return round(median(vals),3) if vals else None
    return dict(takes=len(rows),players=len({r['player'] for r in rows}),
        positions=len({(r['work'],r['position']) for r in rows}),
        median_side_s=[timing([r['durations'][i] for r in rows]) for i in (0,1)],
        median_observed_ms={k:timing([r[k] for r in rows if r[k] is not None])
                            for k in ('last_before_ms','first_after_ms')},
        **{key:weighted(key) for key in FLAGS})


def tests():
    # A ringing chord through the boundary is not active continuation.
    x=measure([(0,65,0.,1.9),(1,70,1.01,1.35)],0,1,2)
    assert x['neither'] and x['carry'] and x['boundary'] and x['no_attack_500ms']
    x=measure([(0,65,0.,.71),(1,67,.72,.99),(2,69,1.,1.29),(3,67,1.3,1.9)],0,1,2)
    assert x['both'] and x['step_both'] and x['late_before'] and not x['carry']
    assert x['first_after_ms']==300 and x['last_before_ms']==280 and x['no_attack_1000ms'] is None
    x=measure([],0,1,2)
    assert x['neither'] and not x['carry'] and not x['boundary']


def main():
    tests()
    assert digest(ZIP)==ARCHIVE and digest(LINK)==ALIGN_SHA
    music=scores(ZIP)
    takes=json.loads(LINK.read_text())
    _,midi,bass,_=align.readzip(ZIP)
    assert len(midi)==len(takes)==175
    rows=[]
    rejected=Counter()
    for t in takes:
        tag=t['piece'],t['player'],t['take']
        raw=midi[tag]
        if t['source']!='auto':
            assert tag in bass
            lookup={i:raw[j][1] for i,j in bass[tag]}
            assert all(g['t']==lookup.get(g['id']) for g in t['groups'])
        rows.extend(collect(t,music[tag[0]],raw,rejected))
    by_pos=defaultdict(list)
    for r in rows:
        assert sum(r[k] for k in ('neither','both','before_only','after_only'))==1
        by_pos[r['work'],r['position']].append(r)
    positions=[dict(work=w,arrival=i,kind=v[0]['kind'],bar=v[0]['bar'],
                    bass=v[0]['bass'],written=v[0]['written'],**summary(v))
               for (w,i),v in sorted(by_pos.items())]
    panels={}
    for kind in ('through','rest','end'):
        pool=[r for r in rows if r['kind']==kind]
        groups={'all':pool,'manual':[r for r in pool if r['alignment']!='auto'],
            'single_figure':[r for r in pool if not r['multi']],
            'long_both':[r for r in pool if min(r['durations'])>=1.2],
            'long_arrival':[r for r in pool if r['durations'][1]>=1.2],
            'A2_D3':[r for r in pool if r['bass']==[45,50]]}
        for label,subset in [('all',pool),('A2_D3',groups['A2_D3'])]:
            groups[label+'_sounding_1s']=[r for r in subset if min(r['durations'][1],r['bass_key_s'])>=1.090]
            groups[label+'_sounding_14']=[r for r in subset if min(r['durations'][1],r['bass_key_s'])>=1.490]
        groups.update({f'work_{w}':[r for r in pool if r['work']==w] for w in sorted(music)})
        panels[kind]={name:summary(v) for name,v in groups.items()}
        assert len(pool)==rejected[kind+'_included']
        assert rejected[kind+'_candidate']==sum(n for name,n in rejected.items()
            if name.startswith(kind+'_') and not name.endswith('candidate'))
        print(kind,panels[kind]['all'])
    OUT.mkdir(parents=True,exist_ok=True)
    dest=OUT/'joins.jsonl'
    dest.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    audit=dict(archive=ARCHIVE,alignment=ALIGN_SHA,rows=digest(dest),script=digest(Path(__file__)),
        settings=DEFINITION,source=Counter(t['source'] for t in takes),exclusions=rejected,
        panels=panels)
    for name,data in [('summary',audit),('positions',positions)]:
        (OUT/(name+'.json')).write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
