"""Shared meter encoding for written pairs and the player."""
from opportunity import pulse


def idiom(name):
    for stem in ('sicili','gigue','sarabande','allemande','courante','gavot','loure','prelude','air','menuet'):
        if stem in name.lower():
            return stem
    return 'other'


def contexts(style, meter, beat, width):
    # Same duration pair can fill, subdivide, or leave part of its beat open.
    unit = pulse(meter)
    phase = round(beat % unit / unit,5)
    cell = f'{meter}:{width/unit:.4g}:{phase}'
    return ['all',f'{meter}:{width/unit:.4g}',cell,
            cell+(':strong' if not beat else ':interior'),
            f'{idiom(style)}:{cell}']


def forecast(table,ctx,depth=5):
    p = .5
    for k in ctx[:depth]:
        even,dotted = table.get(k,(0,0))
        if k.startswith('other:'):
            continue
        p = (dotted + p*12)/(even+dotted+12)
    return p
