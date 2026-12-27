"""Check held estimates, tie continuity, recording boundaries and prior ledger exposure."""
from fractions import Fraction as Q
from hashlib import sha256
import json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from survey import ROOT,PRE,OUT,sources
from lower import decisions,compact,NEW,WORKS
from measure import run

LEDGERS=['pretrain/round026/banks/editions.json','local/round024/bank/index.json','local/work/signs20/summary.json',
         'pretrain/specials/left/sources.json','player/BAR-SPLITS.json','player/REENTRY-CREDITS.json',
         'player/ANSWER-CREDITS.json','player/PERIOD-CREDITS.json','pretrain/round025/dances/sources.json',
         'pretrain/round027/styles/sources.json','pretrain/round027/styles/siciliano.json',
         'local/pretrain/round-010/data/pdmx-mid.json','local/pretrain/round-011/study/keyboard-list.json']


def exposure():
    info=json.loads((OUT/'survey.json').read_bytes())['candidates']
    ids=set(NEW)|{'5495876','5549919','66851'}
    result={}
    for path in LEDGERS:
        data=(ROOT/path).read_bytes()
        result[path]=dict(sha256=sha256(data).hexdigest(),
                          hits=sorted(k for k in ids if re.search(r'(?<!\d)'+k+r'(?!\d)',data.decode())))
    descriptors={k:{v:info[k][v] for v in ('title','url','license','sha256','mxl')} for k in ids}
    return dict(ledgers=result,candidates=descriptors)


def check():
    # Synthetic, unnamed control intervals in quarters. Tie is held, restrike
    # at the next pulse is a repetition, separated keys do not form a step.
    a=(0,1,40,True)
    keep=(1,2,40,False)
    repeat=(1,2,40,True)
    leap=(1,2,42,True)
    assert decisions('3/4',[a,keep])==('eligible',dict(held=1,short=0))
    assert decisions('3/4',[a,repeat])==('eligible',dict(held=0,short=0,repeat=1,step=0))
    assert decisions('3/4',[a,leap])==('eligible',dict(held=0,short=0,repeat=0,step=1))
    assert decisions('3/4',[a,(2,3,42,True)])==('eligible',dict(held=0,short=0))
    assert decisions('6/8',[a,repeat])[1]['short']==1
    assert decisions('3/4',[a,(0,1,45,True)])[0]=='down_chord'
    assert decisions('3/4',[a,(Q(1,2),2,45,True)])[0]=='polyphony'
    rows=[('3/4',[(t,u,m+d,f)for t,u,m,f in (a,leap)],None,False)for d in (0,3,7)]
    table,_=compact(rows)
    assert table['3/4']['all']['step']==3 and table['3/4']['unique']['step']==1
    reference=json.loads((HERE/'results.json').read_bytes())
    assert run()==reference
    assert not reference['shared']
    for k,work in reference['works'].items():
        for sig,d in work['meters'].items():
            assert sum(d['counts'].values())==d['bars']
            assert d['all'].get('held_n',0)==d['counts'].get('eligible',0)
            for mode in ('all','unique'):
                row=d[mode]
                assert row.get('held',0)+row.get('short',0)<=row.get('held_n',0)
                assert row.get('repeat',0)+row.get('step',0)<=row.get('step_n',0)
                assert row.get('step_n',0)<=row.get('held_n',0)
    hold=reference['summary']['3/4']
    for t in 'CP':
        assert hold['primary']['held'][t]['title']<hold['primary']['held'][t]['pooled']
        assert hold['unique']['held'][t]['title']>hold['unique']['held'][t]['pooled']
    comp=reference['summary']['12/8']
    assert all(r['near']==1 for r in comp['expanded']['step'].values())
    assert comp['external']['step']['S']['near']==0
    assert reference['summary']['6/8']['expanded']['held']['S']['n']==0
    return exposure()


if __name__=='__main__':
    assert __debug__
    print(json.dumps(check(),sort_keys=True,indent=1,ensure_ascii=False))
