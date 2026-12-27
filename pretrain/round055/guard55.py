"""Preserve written support and surrounding gestures when a passage is replanned."""
from collections import Counter

import keyaudit
from r029 import join29
from r054.support54 import windows,tick

require=join29.require


def coverage(p,i):
    # A transient complete sonority during a reattack of the seventh
    # is not evidence for holding its original key into the next bar.
    left,right=p['structure'][i:i+2]
    a=tick(right['t'])
    rows=p['fingering']['assignments']
    keys=[m for m in left['voicing'] if m%12==right['b']%12]
    require(len(keys)==1,'No unique retained key')
    key=keys[0]
    crossing=[r for r in rows if r['track']==2 and r['pitch']==key and r['tick']<a<r['end']]
    require(len(crossing)==1,'Missing held seventh')
    held=crossing[0]
    tempo=[(tick(q),r['mpb']) for (m,q,*_),r in zip(p['bass'],p['trajectory'],strict=True)]
    time=keyaudit.clock(tempo)
    def longest(s):
        spans=windows(rows,s)
        return max([0]+[time(min(held['end'],b))-time(max(held['tick'],a)) for a,b in spans])
    return longest(left),longest(right)


def support(base,p,keep):
    required=join29.sevenths(base,keep)
    written=join29.sevenths(p,keep)
    identity=lambda d:{i:(r['local_pc'],r['degree']) for i,r in d.items()}
    require(identity(required)==identity(written),'Replaced written arrival')
    for i in required:
        for earlier,actual in zip(coverage(base,i),coverage(p,i)):
            require(actual>=min(80*join29.MS,earlier),'Lost simultaneous support at a retained seventh')


def preserve(base,p,flow,marks,keep):
    support(base,p,keep)
    if not flow:return
    start=flow['event']
    stop=start+flow['count']
    slots=base['structure']
    isolated=flow['mode']=='elide'
    hits={(r['tick'],r['pitch']) for r in p['fingering']['assignments'] if r['track']==2}
    for i,(s,v) in enumerate(zip(slots,base['voicelines'],strict=True)):
        j=s['event']
        if keep is not None and j>=keep:break
        if v.get('prior') and (isolated or j<start or j>stop):
            require((tick(s['t']),v['prior'][-1]) in hits,'Lost a previously bound destination')
    if not isolated:return
    # A bridge may split a held key or replace an existing fresh attack.
    # The other playing in the two figures must remain, including all
    # moving lines. Allow natural tempo and key release feedback.
    link=marks['link']
    def keys(piece):
        return [(n['i'],n['m']) for n in piece['actions'] if n['hand']=='R']
    before,after=keys(base),keys(p)
    for i,s in enumerate(slots):
        j=s['event']
        if j<start or j>=stop:continue
        former=Counter(m for k,m in before if k==i)
        actual=Counter(m for k,m in after if k==i)
        if j==start:actual.subtract([link['leftPitch']])
        elif actual[link['m']]==former[link['m']]+1:actual.subtract([link['m']])
        require(former==actual,'Elision displaced a figure')
    def lower(piece):
        return [(n['m'],tick(n['on'])) for n in piece['actions']
                if n['hand']=='L' and start<=slots[n['i']]['event']<stop]
    require(lower(base)==lower(p),'Elision displaced the bass hand')
