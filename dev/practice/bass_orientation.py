"""Test how far a pedal's upper octave can stay underneath the other upper keys.

Diagnostic using the paired practice mount and its previous issued performance.
Never force a voice-leading edge. End the trial if the graph lacks a legal edge.
"""
import json
import sys
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from balance_issued import BASE
import preview,form_test
from passage_audit import capture


def compare(api,c,native,source,n):
    import decisions as dc, play, intent_hold
    from r063 import landing63
    ordinary=dc.grip_path
    perform=play.perform
    follow=landing63.constrain
    anchor='--anchor' in sys.argv
    intended=[tuple(r['voicing']) for r in source['structure']]
    left=source['structure'][0]
    bass=left['b']
    a,b,h=intended[0]
    assert a<bass+12==b<h and a%12==left['degrees'][5]
    assert all(row['b']==bass and row['text']=='_' for row in source['structure'][:n])
    intended[:n]=[(b,h,a+12)]*n
    clock=[r['mpb'] for r in source['trajectory']]
    def fixed(*a,**kw):
        if kw.get('clock33') is None:kw['clock33']=clock
        return perform(*a,**kw)
    def options(sl,home,seed,octaves=(),graph=None,excluded=None):
        # Also run a withdrawal with all native edges left intact. Pruning
        # every other alternative changes weights in the learned graph.
        assert len(sl)==len(intended)
        full=anchor or '--full' in sys.argv
        if full:
            path=ordinary(sl,home,seed,octaves,graph,excluded)
            choices,edges,initial=graph
            for i in range(n+1):
                if intended[i] not in choices[i]:raise ValueError('Missing grip')
            path[:n]=intended[:n]
            if anchor:
                # The reader can reconsider its *next* two grips. Set the
                # return and exit together before protect() takes any vows.
                for i in range(n,6):
                    if intended[i] not in choices[i]:raise ValueError('Missing entrance')
                path[n:6]=intended[n:6]
            if path[n]!=intended[n]:raise ValueError('Changed arrival')
            for i in range(6 if anchor else n):
                weight=edges[i][choices[i].index(path[i]),choices[i+1].index(path[i+1])]
                if weight<=0 or dc.constraint(sl[i],sl[i+1],path[i],path[i+1],sl[i+2])>=35:
                    raise ValueError('Forbidden edge into slot '+str(i+1))
            return path
        limits={}
        for i,(s,grip) in enumerate(zip(sl,intended)):
            choices=dc.vocabulary(s,home,octaves,i,excluded)
            if grip not in choices:raise ValueError('No grip in slot '+str(i))
            limits[i]=set(choices)-{grip}
            if excluded:limits[i].update(excluded.get(i,()))
            if i and i<=n and dc.constraint(sl[i-1],s,intended[i-1],grip,
                       sl[i+1] if i+1<len(sl) else None)>=35:
                raise ValueError('Forbidden edge into slot '+str(i))
        path=ordinary(sl,home,seed,octaves,graph,limits)
        assert list(path)==intended
        return path
    def constrain(i,mass,choices,old,right):
        keep=follow(i,mass,choices,old,right)
        if not anchor or i>5:return keep
        for j in (i,i+1):
            if j>5:continue
            if intended[j] not in choices[j]:raise ValueError('No entrance')
            keep=keep and (old if j==i else right)==intended[j]
            for k,g in enumerate(choices[j]):
                if g!=intended[j]:
                    if j==i:mass[k,:]=0
                    else:mass[:,k]=0
        if mass.sum()<=0:raise ValueError('Empty permitted continuation')
        return keep
    with patch.object(dc,'grip_path',options),patch.object(play,'perform',fixed), \
         patch.object(landing63,'constrain',constrain),intent_hold.policy(source):
        return native(**c)


def take(api,config,n):
    reader=api['reader']
    native=reader.chains
    outcomes=[]
    def trial(**kw):
        original=native(**kw)
        if not n:
            outcomes.append(original)
            return original
        try:
            new=compare(api,kw,native,original,n)
        except ValueError as error:
            outcomes.append(str(error))
            return original
        outcomes.append(new)
        return new
    with patch.object(reader,'chains',trial):
        result=capture(api,dict(config,tries=1))
    assert len(outcomes)==1
    s=outcomes[0]
    if isinstance(s,str):return dict(error=s)
    return dict(**result,grips=[x['voicing'] for x in s['structure']],clock=[e['mpb'] for e in s['trajectory']],
                actions=[[r['action'],r['mode']] for r in s['trajectory']],hand=s['fingering']['assignments'])


def compare_contacts(base,r):
    stop=base['bass'][5]
    held=lambda x:sorted((e['m'],e['tick'],e['end']) for e in x['contacts'] if e['hand']=='L')
    beyond=lambda x:[f for f in x['hand'] if f['tick']>=20*960]
    onset=lambda x:[(f['m'],f['on']) for f in x['contacts'] if f['on']>=stop]
    opening=lambda x:[f for f in x['contacts'] if f['on']<stop and f['hand']=='R']
    assert set(f['m']%12 for f in opening(r))=={2,5,9}
    return dict(tempo=base['clock']==r['clock'],bass=held(base)==held(r),tail=beyond(base)==beyond(r),
                onset=onset(base)==onset(r),actions=base['actions']==r['actions'],
                exitGrip=base['grips'][5:]==r['grips'][5:],head=r['grips'][:5],
                strikes=len(opening(r)),lowFifths=sum(f['m']==57 for f in opening(r)))

if __name__=='__main__':
    assert __debug__ and preview.PAIRED
    files,info=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    out={}
    for level in (25,50,75,100):
        raw=json.loads((BASE/f'listen/65445/pedal-{level}.json').read_bytes())
        c=raw['config']
        ref=take(api,c,0)
        assert raw['fresh']['bridge']['sha256']==ref['sha256']
        out[level]={0:ref}
        for n in (5,4,3):
            r=take(api,c,n)
            if 'error' not in r:
                r['changes']=compare_contacts(ref,r)
            print(level,n,r.get('error') or r['changes'],flush=True)
            out[level][n]=r
    name='orientation_anchor' if '--anchor' in sys.argv else 'orientation_full' if '--full' in sys.argv else 'orientation'
    (BASE/'register'/(name+'.json')).write_text(json.dumps(dict(session=info['session'],rows=out))+'\n')
