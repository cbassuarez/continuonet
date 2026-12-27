"""Attach measured bass alignment and previously sounding keys to the source event IDs."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,sys,zipfile
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
sys.path.insert(0,str(ROOT/'player'))
import align
PINS={'local/work/acord.zip':'4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c',
      'player/align.py':'cd5e7578e85f2f32db9ce0349c51e2f8225802116704a3ee65fee9932bd7ba20',
      'local/work/aligned.json':'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
      'local/round022/gesture/rows.jsonl':'7c29769b84f1e339f532b9e5693b01ac4b99af494093e9f5e1a2fdb274847f70'}
def sha(path):return sha256(path.read_bytes()).hexdigest()
def save(file,doc):(D/file).write_text(json.dumps(doc,indent=1,allow_nan=False)+'\n')

def events():
    for rel,h in PINS.items():assert sha(ROOT/rel)==h
    times={(r['piece'],r['player'],r['take']):[g['t'] for g in r['groups']]
            for r in json.loads((ROOT/'local/work/aligned.json').read_bytes())}
    blocks=defaultdict(list)
    for r in map(json.loads,(ROOT/'local/round022/gesture/rows.jsonl').read_bytes().splitlines()):
        blocks[(r['work'],r['player'],r['take'])].append(r)
    data=[]
    with zipfile.ZipFile(ROOT/'local/work/acord.zip') as z:
        tracked=set()
        for name in sorted(z.namelist()):
            if not name.startswith('ACoRD') or '/Performances/' not in name or not name.endswith('.mid'):continue
            player,piece,_,take=Path(name).stem.split('_')
            tag=int(piece),player,int(take)
            assert tag not in tracked
            tracked.add(tag)
            keys=align.load_midi(z.read(name))
            anchor=times[tag]
            used=set()
            prev=-1
            for r in blocks[tag]:
                i=r['position']
                assert prev<i
                prev=i
                assert not used.intersection(r['ids'])
                used.update(r['ids'])
                a=anchor[i]
                m,t,d=zip(*(keys[j] for j in r['ids']))
                assert list(m)==r['keys'] and r['width']==t[-1]-t[0]
                if r['width']:assert r['ratio']==(t[1]-t[0])/r['width']
                assert t[0]>=a-.060 and t[-1]<=min(a+.240,anchor[i+1]-.061)
                assert min(x+y for x,y in zip(t,d))>=t[-1]+.032
                # Conservative occupancy screen: includes a prior high bass if ambiguous.
                held=any(m>=max(48,r['bass']+3) and t<a-.060 and t+d>a for m,t,d in keys[:r['ids'][0]])
                data.append(dict(r,tag=tag,held=held,early=t[0]<a,first=t[0]-a,
                                 start=t[0],finish=t[-1]+.032,available=anchor[i+1]-a))
        assert set(times)==tracked and len(tracked)==175
    assert len(data)==5706
    return data

def main():
    data=events()
    report={}
    for label,pred in [('all',lambda x:True),('post',lambda x:not x['early']),('free',lambda x:not x['early'] and not x['held'])]:
        report[label]={}
        for w in range(1,6):
            rows=[x for x in data if pred(x) and x['work']==w]
            n=Counter(x['tag'] for x in rows if x['kind']=='up')
            r=dict(counts=Counter(x['kind'] for x in rows),up_takes=len(n),up_players=len(set(k[1] for k in n)),
                   up_prior3=sum(max(0,v-3) for v in n.values()),positions=len(set(x['position'] for x in rows if x['kind']=='up')))
            print(label,w,r)
            report[label][w]=r
    save('inventory.json',dict(pins=PINS,method=sha(Path(__file__)),groups=report))
if __name__=='__main__':main()
