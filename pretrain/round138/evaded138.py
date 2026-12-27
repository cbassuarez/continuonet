"""Recover the existing evaded arrival vocabulary across a real played cut."""
from contextlib import contextmanager
from copy import copy
from unittest.mock import patch
import cadence9,decisions

def promised(prior,slot):
    if not prior or not prior['owed'] or slot['role'] not in ('53','_'):return []
    old=prior['last']
    if old['role']not in ('53','7','_') or (slot['b']-old['b'])%12 not in (1,2):return []
    home=(old['b']-7)%12
    if (int(old['degrees'].get('3',-1))!=(home-1)%12 or
        slot['degrees'].get(3,slot['degrees'].get('3'))!=home):return []
    hand=prior['physical']
    return [[j,m-1,m] for j,m in prior['owed'] if m%12==home and old['grip'][j]==m-1
            and any(n['pitch']==m-1 and n['track']==2 and n['end']==hand['cut'] for n in hand['rows'])]

def trials(native,allowed,state,first):
    yield from native
    if allowed and promised(state,first['structure'][0]):
        yield 'evaded',False,False,False,None

@contextmanager
def arrival(state,previous):
    old=previous(state['last'])
    native=decisions.vocabulary
    def opening(s,home,octaves,i,excluded=None):
        if not i:
            if ((old.b-home)%12!=7 or old.degrees.get(3)!=(home-1)%12 or
                cadence9.classify([old,s],1,home,0,False)!='evaded'):
                raise ValueError('No deceptive cadence at this cut')
            s=copy(s)
            s.arrival='evaded'
        return native(s,home,octaves,i,excluded)
    with patch.object(decisions,'vocabulary',opening):yield

def confirm(state,value,result):
    first=value['structure'][0]
    owed=promised(state,first)
    guide=list(first['voicing'])
    hand=result['after']['body']
    start=hand['starts'][-1]
    upper=[(n['pitch'],n['tick']-start,n['end']-start) for n in hand['physical']['rows']
           if n['track']==2 and n['tick']>=start]
    if (not owed or guide[-1]-guide[0]!=12 or guide[0]%12!=owed[0][2]%12 or
        any(guide[j]!=t or not any(m==t and a==0 for m,a,b in upper)for j,_,t in owed)):
        raise ValueError('Missing doubled third or leading note resolution')
    return dict(motions=owed,grip=guide)
