"""Feed two verified, separately solved studies to the unchanged local sampler."""
import argparse
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
from controlled import examples
from check_rank import HERE, LOCAL, observe
import matched


def held(cfg, event, stop):
    """Only a pre-commit release instruction. No MIDI note changes after the solve."""
    import grips04, reader
    choose = grips04.choose
    def place(p, i, events, quiet):
        notes = choose(p, i, events, quiet)
        if p.env.sl[i].event == event:
            return [(a,stop if h=='L' and kind=='bass' else b,m,h,kind,v)
                    for a,b,m,h,kind,v in notes]
        return notes
    with patch.object(grips04, 'choose', place):
        return reader.chains(**cfg, distribution='ranked')


def schedule(p, until):
    import acoustics11, record
    sec = record.clock(p)[1]
    notes = [[n['m'],sec(n['on']),sec(n['end']),int(high)]
            for n,high in zip(p['actions'],acoustics11.registered(p),strict=True) if n['on']<until]
    return dict(identity=p['round023']['sha256'], notes=notes)


def bass(cfg):
    import reader, record
    event = 5
    a,b = (reader.chains(**cfg,distribution=d) for d in ('lottery','ranked'))
    def note(p):
        return [n for n in observe(p)['left'] if n[3]==0][event]
    start, later, key, channel = note(a)
    _, earlier, _, _ = note(b)
    assert key == 53 and channel==0 and earlier<later
    sham = held(cfg,event,earlier)
    assert reader.verified23(sham) == reader.verified23(b)
    c = held(cfg,event,later)
    assert note(c)==note(a)
    finish = round(b['bass'][event+1][1]*960)
    def context(p):
        z=observe(p)
        return sorted((t,min(u,finish),m,h) for t,u,m,h in z['left']+z['right']
                      if t<finish and (t,m,h)!=(start,key,0))
    assert context(c)==context(b)
    assert all(c[k]==b[k] for k in ('structure','expanded','registration','bass','key','seed','instrument'))
    assert c['round023']['omit']==b['round023']['omit']
    sec=record.clock(b)[1]
    assert all(record.clock(c)[1](t/960)==sec(t/960) for t in range(0,finish+1,120))
    return dict(instrument=b['instrument'],case='bass',window=[sec(earlier/960),sec(later/960)],
                origin=sec(start/960),key=key,source=a['round023']['sha256'],
                sham=sham['round023']['sha256'],stop=sec(finish/960),
                arms=[schedule(p,finish/960) for p in (b,c)])


def ornament(cfg, entry):
    import reader, record
    a, clocks = matched.reference(cfg)
    with matched.control(a,clocks):
        b=reader.chains(**cfg,distribution='ranked')
    assert a['round023']['sha256']==entry['original'] and b['round023']['sha256']==entry['matched']
    slot = a['structure'][entry['first']]
    sec = record.clock(a)[1]
    start,finish=slot['t'],slot['t']+slot['d']
    onset = min(x['tick'] for x in (entry['first_old'],entry['first_new']) if x)/960
    assert start<=onset<finish
    return dict(instrument=a['instrument'],case='ornament',window=[sec(start),sec(finish)],
                origin=sec(onset),stop=sec(finish),arms=[schedule(p,finish) for p in (a,b)])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player',type=Path)
    player=parser.parse_args().player.resolve()
    os.chdir(player)
    sys.path.insert(0,str(player))
    checks=json.loads((HERE/'controlled.json').read_text())
    assert checks['model']==player.name
    inputs=list(examples(player))
    first=next(i for i,r in enumerate(checks['tests']) if r.get('active'))
    cfg=next(c for g,n,c,_ in inputs if g=='practice' and n=='return' and
             c['instrument']=='harpsichord' and c['school']=='continuo')
    cases=[bass(cfg),ornament(inputs[first][2],checks['tests'][first])]
    report=dict(model=player.name,cases=cases)
    (LOCAL/'round023/signal.json').write_text(json.dumps(report,indent=2)+'\n')
    print([{k:v for k,v in r.items() if k!='arms'} for r in cases])


if __name__=='__main__':
    main()
