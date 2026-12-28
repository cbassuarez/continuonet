"""Reconstruct the original lift, including fingering, and make a whole trial decline."""
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from takes161 import read,run,verify,AUDITION,samples

def run_check():
    spec=run.init('161')
    import reader,keyaudit
    from r160 import carry160 as carry
    from r155 import move155
    from r161 import reach161
    parent=read('158','first')
    current=read('161','first')
    inputs={n:c for n,c,m in samples('first')}
    def bad(f,*args):
        try:f(*args)
        except ValueError:return True
        raise AssertionError('forged evidence')
    totals=Counter()
    for label,n,focus in AUDITION:
        c=inputs[n]
        saved=carry.preserve
        def observe(src,prior,trial,details,marks):
            saved(src,prior,trial,details,marks)
            h=trial['fingering']['assignments']
            row=next(x for x in h if x['track']==2)
            for k in ('finger','transfer'):
                if k=='finger':change={'finger':row['finger']%5+1}
                else:change={'transfer':dict(start=0,end=1,fingers=[3,4])}
                fake=dict(trial,fingering=dict(trial['fingering'],assignments=[
                      {**x,**change}if x is row else x for x in h]))
                assert bad(saved,src,prior,fake,details,marks)
                totals[k]+=1
        with patch.object(carry,'preserve',observe):
            p=reader.chains(**c)
        assert verify(p,c)['midi']==current[n]['midi']
        notes,tempo,ppq=keyaudit.decode(reader.verified24(p))
        clk=keyaudit.clock(tempo)
        for i,f in move155.parts(p).items():
            if not f.get('ring160'):continue
            s=p['structure'][i]
            a,b=round(960*s['t']),round(960*(s['t']+s['d']))
            args=notes,clk(a+1)-clk(a),a,b
            reversed_ends=carry.verify(f,*args)
            assert len(reversed_ends)==len(f['ring160'])
            for op in ('old','length','order','index','duplicate','plan','empty','gate'):
                forged=deepcopy(f)
                trace=forged['ring160']
                if op=='old':trace[0][1]-=1
                elif op=='length':trace[0][2]-=1
                elif op=='index':trace[0][0]=2
                elif op=='order':
                    if len(trace)<2:continue
                    trace.reverse()
                elif op=='duplicate':trace.append(trace[0])
                elif op=='empty':trace.clear()
                elif op=='gate':forged['gate']=1.05
                elif op=='plan':forged.pop('move155')
                assert bad(carry.verify,forged,*args)
                totals[op]+=1
            totals.update(grips=1,keys=len(reversed_ends))
        with patch.object(carry,'preserve',side_effect=ValueError('decline this length'))as decline:
            q=reader.chains(**c)
        assert decline.called==(label!='wave')
        assert verify(q,c)['midi']==parent[n]['midi']
        totals.update(reverted=int(decline.called),control=int(not decline.called))
        assert not carry._pending.get()and not move155._moving.get()
    assert totals['reverted']==totals['finger']==totals['transfer']==6 and totals['control']==1
    return totals

if __name__=='__main__':
    totals=run_check()
    path=D/'corruptions.json'
    if '--write'in sys.argv:path.write_text(json.dumps(totals,indent=1,sort_keys=True)+'\n')
    print(totals)
    assert totals==json.loads(path.read_bytes())
