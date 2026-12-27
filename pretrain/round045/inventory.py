"""Read only the existing local, digest-bound R040 development snapshots."""
import gzip,hashlib,pickle,json,sys
from pathlib import Path
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
STORE=ROOT/'local/round040/intent'
BASE=ROOT/'local/round044/player-c54b40fc27ad'
L=ROOT/'local/round045'
sys.path[:0]=[str(D),str(BASE)]
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs():
    meta=json.loads((D.parent/'round040/intent/results.json').read_bytes())
    index=(STORE/'index.json').read_bytes()
    assert sha(index)=='ca610b19d9f278d0e9ebf1a61ae56d4e204d6fb264e271aed0642811dca2854c'
    for row in json.loads(index)['results']:
        path=STORE/row['path']
        assert path.resolve().parent==STORE
        data=path.read_bytes()
        assert sha(data)==row['digest']
        pair=pickle.loads(gzip.decompress(data))
        assert pair['source']['round022']['sha256']==row['source']==sha(pair['source_midi'])
        assert pair['final']['round024']['sha256']==row['final']==sha(pair['final_midi'])
        yield pair

def shape(p):
    bass=[s['b'] for s in p['structure'] if s['cycle']==0]
    return tuple((m-bass[0])%12 for m in bass)

def windows():
    import os
    os.chdir(BASE)
    import reader,keyaudit
    from r038 import answer38 as a
    for pair in pairs():
        q=pair['final']
        if not q['round024']['ground28'].get('selected'):continue
        raw=keyaudit.decode(pair['final_midi'])
        for k in q['round024']['ground28']['held']:
            try:grip=a.original(q,k+1,raw)
            except (ValueError,a.Decline):continue
            yield pair,raw,grip

def audit():
    n=Counter()
    designs=Counter()
    masks=defaultdict(Counter)
    for pair,raw,g in windows():
        n['grips']+=1
        p,q=pair['source'],pair['final']
        designs[shape(q)]+=1
        s=p['structure'][g.slot]
        labels=set()
        for rank,part in enumerate(p['voicelines'][g.slot]['strikes']):
            role=next(x for x,note in g.s.degrees.items() if s['voicing'][rank]%12==note)
            if len(part)<3:continue
            for j,(a,b,c) in enumerate(zip(part,part[1:],part[2:])):
                if a[0]!=c[0] or abs(a[0]-b[0]) not in (1,2):continue
                if not a[2]<=b[1]<b[2]<=c[1]:continue
                labels.add('closed')
                target=next((x for x,k in g.s.degrees.items() if a[0]%12==k),0)
                if target in (3,5):
                    labels.add('match')
                    if target==role:
                        labels.add('same')
                        if len(part)==3:labels.add('whole')
                elif target==8:labels.add('root')
                else:labels.add('off')
                masks[role][target]+=1
        n.update(labels)
    print(n,masks,len(designs),designs.most_common(4))
if __name__=='__main__':audit()
