"""Retrospective simultaneous-note audit. Independent of training and player decisions."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
for env in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[env]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round028'
FROZEN=json.loads((HERE/'frozen.json').read_bytes())
ARMS={'ordinary':'local/round027/player-649a11f52f6e','reserved':'local/round028/player-63e9d31926b2'}
FOCUS=(0,1,2,3,8,9)
PANELS=('pilot','test')


def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':'),default=lambda a:a.item()).encode()).hexdigest()


def refs(panel,arm):
    r=json.loads((LOCAL/(panel+'-'+arm+'.json')).read_bytes())
    assert r['requests']==digest(FROZEN[panel])
    assert r['model']==Path(ARMS[arm]).name
    return r['rows']


def longest(notes,lo,hi,grip,bass,cross,clock):
    """Intersect five windows in tick space, taking time from MIDI tempo events."""
    a,b,held=cross
    assert held in grip and len(set(grip))==3
    lo=max(lo,a)
    hi=min(hi,b)
    if hi<=lo:return 0
    spans=[(lo,hi)]
    for pitch,track in [(bass,0),*((m,2) for m in grip if m!=held)]:
        spans=[(max(x,t),min(y,u)) for x,y in spans for t,u,k,h in notes
               if h==track and k==pitch and x<u and y>t]
        if not spans:return 0
    # Merge adjacent coverage, never count a gap or consult another held note.
    union=[]
    for x,y in sorted(spans):
        if union and union[-1][1]>=x:union[-1][1]=max(y,union[-1][1])
        else:union.append([x,y])
    return max(clock(y)-clock(x) for x,y in union)


def check_boundaries():
    cross=(20,400,60)
    chord=[(0,500,36,0),(*cross,2),(70,130,64,2),(150,200,64,2),
           (180,300,76,2),(0,500,67,2)]
    def width(notes,span=cross,clock=lambda t:t):
        return longest(notes,0,500,(60,64,67),36,span,clock)
    assert width(chord)==60                     # The gap stays a gap.
    assert width(chord[1:])==0                  # Bass is necessary.
    assert width(chord[:2]+chord[4:])==0       # Upper octave cannot replace E.
    assert width(chord,(40,80,60))==10          # Crossing note clips the interval.
    assert width(chord,(130,150,60))==0
    assert width(chord,clock=lambda t:min(t,175)+max(t-175,0)*3)==100


def measure(p,g,notes,clock,ppq):
    j=g['index']
    a,b=p['structure'][j-1:j+1]
    src,dst=tuple(g['src']),tuple(g['dst'])
    assert tuple(a['voicing'])==src and tuple(b['voicing'])==dst
    start,join,end=(round(v*ppq) for v in (a['t'],b['t'],b['t']+b['d']))
    assert (start,join)==(g['start'],g['join'])
    right=[(t,u,k) for t,u,k,h in notes if h==2 and t<join and u>start]
    assert len(right)==g['frames'] and digest(right)==g['before']
    unit=1000*ppq
    fresh=[(t,k) for t,u,k in right if t>=start]
    late=[(t,k) for t,k in fresh if clock(t)-clock(start)>=150*unit]
    rich=any(k not in src for t,k in fresh)
    outside=any(k%12 not in {m%12 for m in src} for t,k in fresh)
    assert len(set(right))==len(right)
    category=('outside_pc' if outside else 'other_octave' if rich else
              'repeated_key' if len({k for t,u,k in right})<len(right) else 'placement')
    v=dict(event=j,contacts=len(right),fresh=len(fresh),instants=len({t for t,k in fresh}),
           pitches=len({k for t,u,k in right}),kind=category,late=len(late),
           off_late=sum(k not in src for t,k in late),issues=g['issues'])
    if not g['issues']:
        held,=set(src)&set(dst)
        cross,=[r for r in right if r[2]==held and r[0]<join<r[1]]
        assert list(cross[:2])==g['ties'][0] and len(g['ties'])==1
        pre=longest(notes,start,join,src,a['b'],cross,clock)
        post=longest(notes,join,end,dst,b['b'],cross,clock)
        d=min(pre,post)
        v.update(held=held,ms=[round(pre/unit,5),round(post/unit,5)],
                 any=d>0,ms80=d>=80*unit,ms150=d>=150*unit)
    return v


def replay(arm):
    player=ROOT/ARMS[arm]
    manifest,=player.glob('r0*/manifest.json')
    meta=json.loads(manifest.read_bytes())
    assert meta['sha256'].startswith(player.name[7:])
    for k,v in meta['files'].items():
        assert sha256((player/k).read_bytes()).hexdigest()==v
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit
    assert Path(reader.__file__).resolve().parent==player
    answer={}
    for panel in PANELS:
        cases=FROZEN[panel]
        results=[]
        for i,(item,saved) in enumerate(zip(cases,refs(panel,arm),strict=True)):
            if i%16==0:print(arm,panel,i,flush=True,file=sys.stderr)
            cfg=item['cfg']
            try:
                p=reader.chains(**cfg)
            except reader.NoReading as e:
                assert saved['declined']==[r['stage'] for r in e.args[1]]
                results.append(dict(declined=saved['declined']))
                continue
            data=reader.verified24(p)
            assert sha256(data).hexdigest()==saved['midi']
            notes,tempo,ppq=keyaudit.decode(data)
            assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
            clock=keyaudit.clock(tempo)
            assert saved['left']==digest([n for n in notes if n[-1]!=2])
            events=[measure(p,g,notes,clock,ppq) for g in saved['guides']]
            assert len(events)==cfg['passes']
            results.append(dict(midi=saved['midi'],events=events))
        answer[panel]=results
    print(json.dumps(answer,separators=(',',':')))


def summarize(rows,cases,indices):
    played=[rows[i]['events'] for i in indices if 'events' in rows[i]]
    all_events=[e for take in played for e in take]
    eligible=[e for e in all_events if not e['issues']]
    counts=dict(requests=len(indices),played=len(played),
                requested_statements=sum(cases[i]['cfg']['passes'] for i in indices),
                played_statements=len(all_events),issue_free=len(eligible))
    counts['complete']=sum(all(not e['issues'] for e in t) for t in played)
    for key in ('any','ms80','ms150'):
        counts[key]=sum(r[key] for r in eligible)
        counts['all_'+key]=sum(all(e.get(key,False) for e in t) for t in played)
    def extra(items):
        return dict(n=len(items),contacts_gt3=sum(e['contacts']>3 for e in items),
                    fresh_gt3=sum(e['fresh']>3 for e in items),pitches_gt3=sum(e['pitches']>3 for e in items),
                    instants_gt3=sum(e['instants']>3 for e in items),
                    kind=Counter(e['kind'] for e in items),late=sum(bool(e['late']) for e in items),
                    off_late=sum(bool(e['off_late']) for e in items),
                    late_placement=sum(e['kind']=='placement' and bool(e['late']) for e in items))
    counts.update(all_activity=extra(all_events),eligible_activity=extra(eligible))
    return counts


def main():
    assert __debug__
    check_boundaries()
    if len(sys.argv)>1:
        replay(sys.argv[1])
        return
    report={}
    for arm in ARMS:
        data=subprocess.check_output([sys.executable,'-IB',str(HERE/'overlap.py'),arm])
        report[arm]=json.loads(data)
        for panel in PANELS:
            print(arm,panel,summarize(report[arm][panel],FROZEN[panel],range(len(FROZEN[panel]))),flush=True)
    summarize_all(report)



def transitions(report,panel):
    paired=[(i,x['events'],y['events']) for i,(x,y) in enumerate(zip(
        report['ordinary'][panel],report['reserved'][panel],strict=True))
        if 'events' in x and 'events' in y]
    out={}
    for threshold in ('any','ms80','ms150'):
        totals=Counter()
        losses=[]
        for i,before,after in paired:
            for a,b in zip(before,after,strict=True):
                assert a['event']==b['event']
                x,y=a.get(threshold,False),b.get(threshold,False)
                totals[('maintained' if y else 'lost') if x else ('gained' if y else 'neither')]+=1
                if x and not y:losses.append([i,a['event']])
        out[threshold]=dict(totals=totals,losses=losses)
    return out


def summarize_all(report):
    summary={}
    for panel in PANELS:
        cases=FROZEN[panel]
        groups={'all':list(range(len(cases)))}
        if panel=='pilot':groups['audition']=list(FOCUS)
        else:
            for design in sorted({x['design'] for x in cases}):
                groups[design]=[i for i,x in enumerate(cases) if x['design']==design]
        groups['selected']=[i for i,x in enumerate(refs(panel,'reserved'))
                            if x.get('details',{}).get('ground28',{}).get('selected')]
        summary[panel]={label:{arm:summarize(report[arm][panel],cases,ids) for arm in ARMS}
                        for label,ids in groups.items()}
    out=dict(frozen=sha256((HERE/'frozen.json').read_bytes()).hexdigest(),
             archives={k:sha256((ROOT/path).with_suffix('.zip').read_bytes()).hexdigest()
                       for k,path in ARMS.items()},focus=FOCUS,summary=summary,rows=report,
             paired={p:transitions(report,p) for p in PANELS})
    (HERE/'overlap.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
