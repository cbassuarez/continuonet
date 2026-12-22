"""Check score alignment, attack boundaries, support and sign of the recorded decision."""
import json
from compare import DEST, HERE, PPQ, part_stats, sha256
from cadence_sources import Note


def boundaries():
    def inspect(ns,after=False):
        return part_stats(ns,0,PPQ,after,45,45)
    a = Note(-PPQ,PPQ//2,60,28)
    b = Note(PPQ//2,PPQ,62,29)
    c = Note(PPQ,2*PPQ,60,28)
    assert inspect([a,b,c]) == dict(attacks=1,run=2,steps=2,turns=1,extent=2,
                                    sounding=[-1,.5,1],midi=[60,62,60])
    assert inspect([a,b,c],True)['run']==1
    assert inspect([a,b]) is None
    assert inspect([a,c]) is None
    assert inspect([a._replace(end=2*PPQ)])['attacks']==0
    assert inspect([a._replace(midi=44),b,c]) is None
    assert inspect([a,b,c._replace(midi=62,step=29)])['turns']==0


def audit():
    facts = json.loads((DEST/'summary.json').read_bytes())
    assert facts==json.loads((HERE/'results.json').read_bytes())
    assert facts['sha256']['PROTOCOL.md']==sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest()
    expected = {'op01':('op01n06b','10',[55,54],[71,73,71,70]),
                'op03':('op03n04a','17',[52,54],[71,74,73,71,70]),
                'peri':('peri_euridice_scene_5','3',[53,55],[67,65,64,62])}
    for src,(name,bar,bass,path) in expected.items():
        p = DEST/(src+'.jsonl')
        assert sha256(p.read_bytes()).hexdigest()==facts['sha256'][p.name]
        rows = list(map(json.loads,p.open()))
        assert len({(r['movement'],r['arrival']) for r in rows}) == len(rows)
        witness = next(r for r in rows if r['movement']==name and r['measure']==bar)
        assert witness['kind']=='HC' and witness['bass']==bass
        assert path in [v['midi'] for v in witness['one']['curves'].values()]
        for r in rows:
            for k,n in [('one',1),('two',2),('after',1)]:
                if not r[k]:
                    continue
                for v in r[k]['curves'].values():
                    assert v['attacks']==sum(0<offset<n for offset in v['sounding'])
                    assert v['sounding']==sorted(set(v['sounding']))
                    assert v['turns']<=v['steps'] and v['run']<=v['steps']
        if src!='peri':
            m = facts[src]['one']['movement']
            assert m['ci'][0][0]<0<m['ci'][1][0]
            assert m['ci'][0][3]<0<m['ci'][1][3]
            assert facts[src]['one']['duration']['ci'][0][0]<0
    print('Boundary, witness, row, and decision checks passed.')


if __name__=='__main__':
    boundaries()
    audit()
