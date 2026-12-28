"""Run the failed placement candidate in an isolated native process. Never change the sealed bundle."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
import os

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=json.loads((HERE.parent/'round106/candidate.json').read_text())
PLAYER=ROOT/'local/round106'/BASE['source']
os.chdir(PLAYER)
sys.path[:0]=[str(HERE),str(PLAYER)]
import reader, assess10
from r023 import placement
from opportunity import logits

@contextmanager
def proposal(w):
    old=placement.predict
    try:
        if w is not None:
            placement.predict=lambda *args: logits(w,*args)
        yield
    finally:
        placement.predict=old


def trial(text,seed,bpm,amount,w,ranked):
    with proposal(w):
        p=reader.chains(text,key='C',meter=4,passes=1,bpm=bpm,seed=seed,school='couperin',
                        florid=amount,distribution='ranked' if ranked else 'lottery')
    trace=p['round024']
    assert trace['verified']
    attacks=[(a['m'],a['on'],a['end'],a['hand']) for a in p['actions']]
    return dict(sha256=sha256(assess10.encode(p)).hexdigest(),omit=trace['omit'],
        budget=trace['allocation']['budget'],notes=len(attacks),attacks=attacks)


def main():
    weights=json.loads((HERE/'time.json').read_text())['mobile']['weights']
    panel=[]
    text='C3*2 G2*2 | A2*1 F2*1 G2*2 | C3*4'
    for i in range(9):
        seed=42017+i
        bpm=(68,116)[i%2]
        amount=.5 if i else 0
        rows={}
        for k in ('lottery','incumbent_ranked','written','both'):
            try:
                rows[k]=trial(text,seed,bpm,amount,weights.get(k),k!='lottery')
            except reader.NoReading as exc:
                rows[k]=dict(error=str(exc)[:180])
        if all('attacks' in r for r in rows.values()):
            assert len(set(r['budget'] for r in rows.values()))==1
            if not i:
                assert len(set(r['sha256'] for r in rows.values()))==1
            for r in rows.values():
                r['changes_vs_lottery']=len(set(r['attacks'])^set(rows['lottery']['attacks']))
        for r in rows.values():
            r.pop('attacks',None)
        panel.append(dict(seed=seed,bpm=bpm,amount=amount,conditions=rows))
        print(seed,[(k,r.get('changes_vs_lottery','failed')) for k,r in rows.items()],flush=True)
    (HERE/'performance.json').write_text(json.dumps(dict(parent=BASE['checkpoint'],text=text,trials=panel),indent=1)+'\n')


if __name__=='__main__':
    main()
