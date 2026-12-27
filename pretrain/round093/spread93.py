"""Hear the chord on the keybed before spending time on a short neighbor."""
from copy import copy

def scheduled(bed,events):
    expected=sorted((a,b,m)for a,b,m,h,_,_ in events if h=='R')
    return expected==sorted((r['a'],r['u'],r['m'])for r in bed.notes if r['hand']=='R')

def settle(p,i,bed,events):
    row=p.log[-1]
    fork=row.get('fork')
    if (row.get('action')!='line' or row.get('type')!='practice' or not fork or
        fork['chosen']!='space' or fork['prefix']!=3 or len(row['keys'])!=3 or
        'handoff'in row or not scheduled(bed,events)):return bed,events
    ix=sorted((r[0],j)for j,r in enumerate(events) if r[3:5]==('R','practice'))
    if [a for a,j in ix]!=list(row['onsets']):return bed,events
    a,b,c=row['onsets']
    chord=[x for x in events if x[3]=='R' and x[4]!='practice']
    # Keep a simultaneous block, later voice, or distinct written line intact.
    if (not chord or any(x[4]not in ('spread','place','division')or x[0]>=b for x in chord)
            or len({x[2]for x in chord})!=len(chord)):return bed,events
    path=[events[j]for _,j in ix]
    if [x[2]for x in path]!=list(row['keys']):return bed,events
    from r092 import room92
    old=dict(on=[a,b,c],keys=row['keys'],events=path,bound=False,handoff=None)
    new=room92.place(p,i,events,old)
    if new is old:return bed,events
    label=row.pop('room92')
    proposed=list(events)
    for (_,j),note in zip(ix,new['events'],strict=True):proposed[j]=note
    kb=p.kb
    trial=copy(kb)
    trial.keys=kb.keys.copy()
    trial.notes=[]
    trial.groups=[(t,v.copy())for t,v in kb.groups[-2:]]
    trial.count=kb.count.copy()
    try:trial.commit(proposed,i,p.b)
    except ValueError:return bed,events
    if not scheduled(trial,proposed):return bed,events
    from voice15 import parts
    from keybed import MS
    import substitution15
    prior=[note for note in kb.notes if note['off']>=kb.abs(p.a)-380*MS]
    if not substitution15.solve(parts(prior+trial.notes),p.tempo15,960)['passed']:return bed,events
    gaps=[kb.sec(y-x)for x,y in zip(new['on'],new['on'][1:])]
    row.update(room92=label,onsets=new['on'],timing=dict(row['timing'],prefix_gaps=gaps),
               fork=dict(fork,ending_seconds=kb.sec(p.b-new['on'][-1])))
    return trial,proposed

def pace(kb,row,part,item):
    """Estimate motion speed after the other finger sounds. Store the complete gaps too."""
    plan=row.get('room92')
    if not plan or len(part)!=3 or [x for m,x,u in part]!=plan['now']:return
    a,b,c=plan['now'];cut=plan['support']
    if not a<cut<b<c:return
    if not any(x==cut for taps in row['strikes']for m,x,u in taps):return
    item.update(spreadSeconds=kb.sec(cut-a),rawSpeed=item['speed'],speed=kb.sec(c-cut)/2)
