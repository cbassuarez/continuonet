"""Re-open the locked R054 measured descriptors without exporting any notes."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
PRE=ROOT/'pretrain/round054/seams'
PLAYER=ROOT/'local/round054/player-0be3c97ec64a'
def digest(p):return sha256(p.read_bytes()).hexdigest()
assert digest(PRE/'measure.py')=='295379e92fe509af7f472289d00dc4af1f10f38e80b14c2238be02cc25a5165c'
assert digest(PLAYER/'keyaudit.py')=='6466b37fd932996a44dc16cd411681180164920d6d8842e90b13784b575ff45e'
sys.path.insert(0,str(PRE))
import measure
sys.path.insert(0,str(PLAYER))
import keyaudit

def source():
    rows,_=measure.read()
    cases=[r for r in rows if r['seam']=='bar' and r['change'] and 'exposed' in r['groups']]
    assert len(cases)==84
    result=[]
    for r in cases:
        if 'loose' in r['groups']:continue
        v=r['groups']['exposed']
        P,D,G=-v['start'],v['offset'],v['gap']
        assert P+D==v['on_to_on'] and G==v['lead'] and P>0 and D>=0
        ok=dict(spacing=P+D>=145000,reset=G>=49000,earlier=P+D-G>=45000,
          before=G>D,after=D>0,short=P+D<=260000,held=-v['principal']>=240000)
        result.append(dict(w=r['w'],m=r['m'],tag=r['tag'],site=r['site'],x=(P/1000,D/1000,G/1000),
             checks=ok,support=v['at']['support'],carry=v['at']['other_carry'],
             written=min(r['match'][1:3])>=.75,manual=r['manual']))
    return result

def eligible(r,wide=False,allow_short=False):
    return all(ok for k,ok in r['checks'].items() if not (k=='held' and allow_short or k=='short' and wide))

def inventory(rows):
    return dict(n=len(rows),players=len({r['m'] for r in rows}),sites=len({r['site'] for r in rows}),
        takes=len({r['tag'] for r in rows}),by_work=Counter(r['w'] for r in rows),
        by_performer=sorted(Counter(r['m'] for r in rows).values()),manual=sum(r['manual'] for r in rows),
        support=sum(r['support'] for r in rows),carry=sum(r['carry'] for r in rows),
        written=sum(r['written'] for r in rows),support_written=sum(r['written'] and r['support'] for r in rows),
        reject=Counter(k for r in rows for k,ok in r['checks'].items() if not ok))

if __name__=='__main__':
    rows=source()
    print('source',inventory(rows))
    for wide in (False,True):
        for short in (False,True):
            for k in ((1,2,3),(4,),(5,)):
                sub=[r for r in rows if r['w'] in k and eligible(r,wide,short)]
                print(wide,short,k,inventory(sub))
