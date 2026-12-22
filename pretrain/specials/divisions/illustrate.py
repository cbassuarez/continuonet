"""Two literal score edits for listening. No model, decisions, or transfer to other inputs."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import argparse

from keyboard import ROOT
from perform_study import prepare, audit
from listening import BANK, render, save


def divide(p):
    import assess10, keyaudit, substitution15
    raw = assess10.encode(p)
    old, tm, ppq = keyaudit.decode(raw)
    assert ppq==960
    audit(p)
    q = deepcopy(p)
    c, = [n for n in q['actions'] if n['m']==72 and n['on']==2 and n['end']==4]
    # A written C–D–C turn, touching the upper neighbour only when the bass
    # and both outer fingers have already settled. Back to C before the cut.
    c['end'] = 3.5
    q['actions'].extend([dict(c,on=3.5,end=3.75,m=74,kind='written-turn'),
                         dict(c,on=3.75,end=4.,kind='written-return')])
    q['actions'].sort(key=lambda n:(n['on'], n['end'], n['m']))
    q['events'] = [[n['m'],n['on'],n['end']-n['on'],n['bass']] for n in q['actions']]
    new = assess10.encode(q)
    ns, clock, ppq = decoded = keyaudit.decode(new)
    assert clock==tm and keyaudit.scan(*decoded)['passed']
    assert Counter(old)-Counter(ns)==Counter([(1920,3840,72,2)])
    assert Counter(ns)-Counter(old)==Counter([(1920,3360,72,2),(3360,3600,74,2),(3600,3840,72,2)])
    solved = substitution15.solve(ns,clock,ppq)
    assert solved['passed']
    q['fingering']['assignments']=solved['assignments']
    checks = audit(q)
    return q,new,checks


def main(source,out,bank):
    prepare()
    from instrument import render as r
    import assess10, record, keyaudit
    assert (r.HERE/'samples.json').read_bytes()==(bank/'samples.json').read_bytes()
    r.HERE=bank
    summaries, waves, midis = {}, {}, {}
    for flavor in ['major','minor']:
        base = source/('gcf-'+flavor)/'steps'
        p = json.loads(base.with_suffix('.json').read_text())
        parent = assess10.encode(p)
        assert parent==base.with_suffix('.mid').read_bytes()
        assert sha256(parent).hexdigest()==p['specials']['midi']
        q, new, metrics = divide(p)
        _, sec = record.clock(q)
        midis[flavor]=new
        waves[flavor]=render(q)
        summaries[flavor] = dict(parent=sha256(parent).hexdigest(),midi=sha256(new).hexdigest(),
                                 checks=metrics,times={k:round(.13+sec(t),4) for k,t in (
                                    ('Ab',2.),('D',3.5),('C',3.75),('G',4.))})
    first, second = [keyaudit.decode(data) for data in midis.values()]
    assert first[1:]==second[1:]
    n, = (Counter(first[0])-Counter(second[0])).elements()
    m, = (Counter(second[0])-Counter(first[0])).elements()
    assert n[:2]==m[:2] and n[0]==3840 and n[2:]==(71,2) and m[2:]==(70,2)
    out.mkdir(parents=True,exist_ok=False)
    levels = [r.meter(x) for x in waves.values()]
    gain = 10**(min(-19.8-max(v[0] for v in levels),-2.4-max(v[1] for v in levels))/20)
    for name,midi in midis.items():
        (out/(name+'.mid')).write_bytes(midi)
        summaries[name].update(save(out/name,waves[name]*gain))
    (out/'checks.json').write_text(json.dumps(summaries,indent=1)+'\n')
    print(summaries['major']['times'])


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--source',type=Path,default=ROOT/'local/specials/runs/roles-mr06')
    cli.add_argument('--bank',type=Path,default=BANK)
    cli.add_argument('--out',type=Path,required=True)
    opt = cli.parse_args()
    main(opt.source.resolve(),opt.out.resolve(),opt.bank.resolve())
