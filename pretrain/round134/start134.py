"""A failed opening cannot serve as the reference for a join."""
from unittest.mock import patch
import voice11
from r129 import entrance129

def retry(failure,state,keep,read,args,kw,layout):
    if (len(failure.args)<2 or not isinstance(failure.args[1],list) or
        not any(r.get('stage')=='harmony, preparation and cadence' for r in failure.args[1]
                if isinstance(r,dict))):raise failure
    original=voice11.Player.prepare
    tried=[]
    def prepare(player,i,protect):
        original(player,i,protect)
        if i:return
        e=player.env
        if len(e.sl)<3 or (keep is not None and e.sl[2].event>=keep):return
        if not entrance129.motion(e.sl[1],e.sl[2]):return
        cp=e.cp
        if (not cp['unprepared'] or any(j!=1 for j,r in cp['unprepared']) or cp['parallels']
            or any(r[-1] is None for r in cp['required_motion'])):return
        before=[list(r) for r in e.path[:3]]
        count=2
        try:layout(player,state,protect)
        except ValueError as exc:
            if str(exc)!='No compatible entrance grip':raise
            entrance129.through(player,state,protect,layout)
            count=3
        tried.append(dict(width=count,was=before,now=[list(r) for r in e.path[:3]],
                          missing=cp['unprepared']))
    with patch.object(voice11.Player,'prepare',prepare):
        try:value=read(*args,**kw)
        except (ValueError,AssertionError):raise failure from None
    if not tried:raise failure
    return value,tried[-1]
