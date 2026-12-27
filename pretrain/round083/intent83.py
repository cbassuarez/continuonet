"""Ask for an already chosen figure among the live proposals for a corrected grip."""

def prepare(s,base):
    s.intents={}
    for i,t in s.targets.items():
        row=base['voicelines'][i]
        if row['action']in ('line','bind'):
            if row.get('type')in ('practice','mr04') or 'fork'in row:continue
            keys=tuple(row.get('keys',()))
            bind=row['action']=='bind'
            if not keys or any(m%12==t['low']%12 for m in (keys[:-1]if bind else keys)):continue
            kind=row.get('type')
            if kind not in ('trill','diminution','neighbor','line','turn','flourish'):continue
            s.intents[i]=dict(kind=kind,keys=keys,bind=bind,rank=row['rank'],
                              nominal=tuple(row.get('nominal',())),steps=tuple(row['steps']))
        elif row['action']=='base':
            # If a legal common third was held through the old approach,
            # keep that quiet contact instead of creating a new moving part.
            if any(n['i']==i and n['hand']=='R'and n['kind']not in ('resolution','spread','place')
                   for n in base['actions']):continue
            third=base['structure'][i]['degrees'][3]
            if any(n['tick']<t['start']<n['end'] and n['pitch']%12==third%12 and n['track']==2
                   for n in base['fingering']['assignments']):
                s.intents[i]=dict(kind='quiet')
    return s

def prior(i):
    from r080.arrival80 import _ACTIVE
    s=_ACTIVE.get()
    return s.intents.get(i)if s is not None else None

def quiet(i):
    q=prior(i)
    return q and q['kind']=='quiet'

def entry(i,gate):
    q=prior(i)
    return 0 if q and q['kind']!='quiet' else gate

def division(i,candidates,gate):
    q=prior(i)
    if not q or q['kind']=='quiet':return gate,None
    if q['kind']!='diminution':return 0,None
    matching=[(tuple(c['attack'])!=q['nominal'],j)for j,c in enumerate(candidates)
              if c['rank']==q['rank'] and bool(c['bind'])==q['bind']and tuple(c['keys'])==q['keys']
              and tuple(c['source']['steps'])==q['steps']]
    return (1,min(matching)[1])if matching else (gate,None)

def ornament(i,pool):
    q=prior(i)
    if q and q['kind']not in ('quiet','diminution'):
        for c in pool:
            rank,shape,keys,bind,_,_,kind=c
            if (kind==q['kind']and rank==q['rank']and bool(bind)==q['bind']and
                    tuple(shape['steps'])==q['steps']and tuple(keys)==q['keys']):return c
