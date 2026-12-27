"""At a written seventh, one still-depressed root may continue past the join."""
from r025.anticipate.anticipate25 import commitments


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def extension(base,trial,cut,approach):
    """Describe an allowed open release. No changes to the original evidence."""
    slots=base['structure']
    src,dst=slots[approach:approach+2]
    join=round(dst['t']*960)
    probe=join+round(dst['d']*960)//5
    require(cut==round(src['t']*960) and set(src['degrees'])=={7,6,3}
            and set(dst['degrees'])=={8,5,3},'not a written seventh')
    def past(p):
        return [n for n in p['actions'] if n['hand']!='R' or round(n['on']*960)<cut]
    before,after=past(base),past(trial)
    require(len(before)==len(after),'earlier attack count')
    delta=[(x,y) for x,y in zip(before,after) if x!=y]
    require(len(delta)==1,'exactly one open contact')
    (x,y),=delta
    tick=round(x['on']*960)
    m=x['m']
    require(x['hand']=='R' and m in src['voicing'] and m in trial['structure'][approach+1]['voicing']
            and m%12==dst['b']%12 and x['i']<approach,'wrong open key')
    require(dict(x,end=y['end'],through=y['through'])==y,'changed earlier attack')
    old,new=[round(n['end']*960) for n in (x,y)]
    require(cut+(join-cut)//5 < old <= join and probe < new,'unrelated release')
    require(y['through']>=dst['event'],'missing carry')
    finger=commitments(base,cut)[tick,2,m]
    require(finger['end']==old and 'transfer' not in finger,'previous transfer')
    return dict(approach=approach,tick=tick,slot=x['i'],pitch=m,original=old,end=new,join=join,finger=finger['finger'])


def locked(base,trial,cut,hold):
    """A comparison record only. Both performances are independently validated."""
    before=commitments(base,cut)
    key=hold['tick'],2,hold['pitch']
    before[key]=dict(before[key],end=hold['end'])
    require(before==commitments(trial,cut),'changed finger or unrelated lift')


def rescue(base,offers,cut,approach,prove,accept):
    for trial,muted,extra in offers:
        try:
            hold=extension(base,trial,cut,approach)
            prove(base,trial,cut,muted,extension=hold)
        except (ValueError,AssertionError):
            continue
        p=accept(trial,extra,cut)
        p['round022']['ground28']['continued39']=hold
        return p
    return base
