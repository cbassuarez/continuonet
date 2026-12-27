"""Boundary checks, independent arithmetic on saved counts, and native illustrations."""
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import player
from extract import anchor,stats
from catalog import OUT,bank


def boundaries():
    note=(1,Q(9,4),64,True)
    # Ending exactly on the pulse, a fresh note on that pulse, or an intervening
    # ornament does not count. A continuing tie is not a fresh attack.
    assert anchor([note],1,-1)==[1,-1,0,1,1]
    assert anchor([(1,2,64,True)],1,-1)[3:]==[0,0]
    assert anchor([note,(2,3,65,True)],1,-1)[3:]==[0,1]
    assert anchor([note,(Q(3,2),2,65,True)],1,-1)[3:]==[0,1]
    assert anchor([note,(2,3,65,False)],1,-1)[3:]==[1,1]
    assert anchor([(1,2,64,False)],1,-1) is None
    stream=[('3/4',[note],None,False),('3/4',[(1,Q(9,4),70,True)],None,False),
            ('2/4',[note],None,False),('3/4',[note],None,False),('3/4',[note],None,True)]
    data,hashes=stats(stream,None)
    assert hashes[0]==hashes[1] and hashes[2] is None
    assert [v['rows'][0][1] for v in data['bars']]==[-1,0,-1,-1]


def verify():
    result=json.loads((HERE/'results.json').read_bytes())
    sources=json.loads((HERE/'sources.json').read_bytes())
    assert len(sources['credits'])==len({x['sha256'] for x in sources['credits'].values()})==20
    assert result['plan']==sha256((HERE/'PLAN.md').read_bytes()).hexdigest()
    assert not result['gate'] and not result['forecast']['passed']
    for group,suite in [('bach','BWV'),('corrette','Corrette')]:
        data=[]
        for key,row in result['suites'].items():
            if not key.startswith(suite) or row['effect'] is None:
                continue
            shift=Q(0)
            for style,direction in [('sarabande',1),('minuet',-1)]:
                a,b=row[style]['carry']
                n,m=row[style]['eligible']
                assert min(n,m)>=4
                shift+=direction*(Q(b,m)-Q(a,n))
            data.append(shift)
        assert abs(float(sum(data)/len(data))-result['primary'][group]['shift'])<1e-12
        # Every swap subtracts twice the contrast of the swapped suites.
        tail=sum(sum(v for u,v in zip(s,data) if u)<=0 for s in product((True,False),repeat=len(data)))
        assert tail==result['primary'][group]['at_least_observed']
    playback=json.loads((HERE/'playback.json').read_bytes())
    records=json.loads((OUT/'reader.json').read_bytes())
    assert sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()==playback['ordered']
    assert not playback['failures'] and sum(map(len,records.values()))==playback['attempts']==96
    assert all(len({row['hash'] for row in triplet.values()})==1 for triplet in records.values())
    return records


def verify_siciliano():
    s=json.loads((HERE/'siciliano.json').read_bytes())
    assert s['plan']==sha256((HERE/'SICILIANO.md').read_bytes()).hexdigest()
    assert s['prior_counts']==sha256((HERE.parents[1]/'round025/dances/counts.gz').read_bytes()).hexdigest()
    assert not s['matched'] and len(s['credits'])==len(s['report'])==5
    assert {k for k,row in s['report'].items() if row['primary']}=={'4593716','4671244'}
    for k,row in s['report'].items():
        assert set(row['meters'])=={'6/8'}
        m=row['metrics']['dotted/6/8']
        assert sum(m['counts'])==m['support']['n'] and m['support']['unavailable']==0
        loss={name:vals[0] for name,vals in m['scores'].items()}
        if row['primary']:
            assert loss['title']<loss['context']<loss['swapped']
        if k=='4688064':
            assert m['counts']==[13,1] and loss['swapped']<loss['context']<loss['title']


def illustrations(records):
    os.chdir(player.PLAYER)
    sys.path.insert(0,str(player.PLAYER))
    import reader,keyaudit,record
    report={}
    for seed in (27075,27071):
        p=reader.chains(**player.config(2,seed,'sarabande','organ'))
        expected=records['organ-beat2-'+str(seed)]['sarabande']
        assert player.contacts(p,2)==expected
        sec=record.clock(p)[1]
        notes,_,ppq=keyaudit.decode(reader.verified26(p))
        hits=[(a,b) for a,b,m,h in notes if h==2 and 4*ppq<=a<=5*ppq]
        held=sum(a==4*ppq and b>5*ppq for a,b in hits)
        report[seed]=dict(seconds=[round(sec(k),6) for k in (4,5)],
                          attacks=len(hits),held=held,group=expected['group'][1],midi=expected['hash'])
    assert report[27075]['held']==report[27075]['attacks']==2 and report[27071]['attacks']==4
    return report


if __name__=='__main__':
    assert __debug__
    boundaries()
    records=verify()
    verify_siciliano()
    examples=illustrations(records)
    bank.write(HERE/'examples.json',examples)
    print('verified',len(records),'title triplets',examples)
