"""Use the inherited repertoire, plus measured changes in three different hand situations."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'round025'))
import auditions as previous


def extra(render,bank):
    additions=previous.extra(render,bank)
    original=json.loads((HERE.parent/'round025/takes.json').read_bytes())
    assert json.loads(json.dumps(bank))==original['cases'] and len(bank)==66
    study=lambda name:json.loads((HERE/'binds'/(name+'.json')).read_bytes())
    source=study('frozen')
    for label,name,seed,inst,arm in (
        ('development','fall',35239,'organ','flight'),
        ('development','offbeat',25636,'harpsichord','offbeat'),
        ('development','offbeat',37482,'organ','release'),
        ('new','below',35239,'organ','support')):
        for quality,suffix in [('V','major'),('v','minor')]:
            def select(r):
                return r['name']==name and r['degree']==quality and r.get('cfg',r)['instrument']==inst and r.get('cfg',r)['seed']==seed
            cfg,=[r['cfg'] for r in source[label] if select(r)]
            row,=[r for r in study(label)['results'] if select(r)]
            assert row['changed'] and row['original']!=row['result']
            pair=[]
            for mode,expected,opts in [('before','original',dict(cfg,anticipate=False)),('after','result',cfg)]:
                tag=arm+'-'+suffix+'-'+mode
                pair.append(tag)
                p=render(tag,opts)
                assert bank[tag]['sha256']==row[expected]
                data=previous.takes.reading(p)
                bank[tag].update(instrument=inst,approach=data['bass'][-2],arrival=data['bass'][-1])
                if mode=='after':
                    news=p['round024']['binds26']
                    assert news['source']==row['original'] and news['selected']
                    assert not previous.check_arrival.confirm(p,quality)
                    bank[tag].update(schedule=news)
            additions['probes'].append([*pair,len(data['bass'])-2,0,2.,inst])
    return additions


if __name__=='__main__':
    previous.takes.main(Path(sys.argv[1]).resolve(),report=HERE,extra=extra)
