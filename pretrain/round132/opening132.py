"""A tone of the opening chord may also begin a strand or a division."""
def starts(kind):
    return kind in ('strand','division') or kind.startswith('diminution-')

def identify(piece):
    # Bind to the exact original onset. A later return of a pitch is never moved.
    grip=piece['structure'][0]['voicing']
    mpb=piece['trajectory'][0]['mpb']
    heads={}
    for n in piece['actions']:
        if n['hand']!='R' or n['i'] or not starts(n['kind']):continue
        tick=round(960*n['on'])
        if n['m'] in grip and tick*mpb<=40*960000:
            heads.setdefault(n['m'],tick)
    return heads

def head(heads,kind,m,tick):
    return heads.get(m)==tick and starts(kind)
