"""No player calls in the design pass."""
from fractions import Fraction
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
LOCAL=ROOT/'local'
BASE=LOCAL/'round050/player-6e58f7de94af'
OUT=LOCAL/'round051/transfer'
LINES=[
 (5,'C','3/4','C3 D3 E3:6 | F3 G2*2'),
 (5,'D','6/8','D3 E3*2 | G3 F#3:6 A2'),
 (5,'Am','3/4','A2 G2*2 | B2:6 F2:763 E2:85#3'),
 (6,'F','6/8','F2 G2 A2:6 | Bb2 G3 C3'),
 (6,'C','3/4','C3 D3*2 | A2 B2:6*2 | F2 G2*2'),
 (6,'Cm','6/8','C3*2 F3 | G2*2 Eb3 | Ab2:763*2 G2:853'),
 (7,'G','3/4','G2 A2*2 | B2:6*2 E3 | C3 A2 D3'),
 (7,'C','6/8','C3 D3 E3:6 | A2 G2*2 | D3*2 G3'),
 (7,'Dm','3/4','D3 C3 Bb2 | E3:6*2 F3 | Bb2:763 A2:85#3*2'),
 (9,'Am','3/4','A2 B2:6 C3 | D3 E3 F3 | G2 D3 E3:#'),
 (9,'F','6/8','F2 G2 C3 | A2:6 Bb2 D3 | G3 E3:6 C3'),
 (9,'Gm','6/8','G2 C3*2 | D3 Eb3*2 | F3 Bb2 A2:6 | Eb3:763 D3:853*2'),
 (12,'D','3/4','D3 E3 F#3:6 | G3 B2 A2 | G2 F#3:6 E3 | D3 E3 A2'),
 (12,'Cm','6/8','C3 D3:6 Eb3 | F3 G3 D3:6 | C3 Bb2 Eb3 | F3 Ab2:763 G2:85n3'),
 (4,'G','3/4','G2 A2*2 | C3*2 D3'),
 (4,'F','6/8','F3 D3*2 | G2*2 C3'),
 (8,'C','3/4','C3 D3*2 | A2 G2*2 | F2 E3:6*2 | D3 G2*2'),
 (8,'Dm','6/8','D3*2 G3 | F3*2 E3:6 | G2 C3*2 | Bb2:763*2 A2:853'),
]
def sha(b):return hashlib.sha256(b).hexdigest()
def freeze(p,obj):
    data=(json.dumps(obj,indent=1)+'\n').encode()
    if p.exists():assert p.read_bytes()==data,p
    else:p.write_bytes(data)
    return sha(data)


def main():
    assert sys.dont_write_bytecode and __debug__
    sys.path.insert(0,str(PRE/'round049/transfer'))
    from design49 import historic,d
    sources={}
    old=[a for _,a in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel','044/unseen/panel',
        '045/transfer/panel','046/transfer/panel','046/challenge/panel','047/transfer/panel','048/transfer/panel',
        '049/transfer/panel','050/behavior/panel','033/recognize/panel'):
        path=PRE/('round'+source+'.json')
        sources[source]=sha(path.read_bytes())
        doc=json.loads(path.read_bytes())
        if source.startswith('033'):old.extend(dict(x,seed=-1) for x in doc['grounds'])
        else:old.extend(historic(doc))
    past={d.shape(a['text']) for a in old}
    shapes=[d.shape(r[-1]) for r in LINES]
    seeds={a['seed'] for a in old}
    print('collisions',[i for i,x in enumerate(shapes) if x in past or shapes.count(x)>1])
    assert len(set(shapes))==len(LINES)==18 and not set(shapes)&past
    panel=[]
    for k,(n,key,meter,text) in enumerate(LINES):
        notes=text.replace('|',' ').split()
        assert len(notes)==n
        assert all(sum(Fraction(x.split('*')[-1]) if '*' in x else 1 for x in bar.split())==3 for bar in text.split('|'))
        end=notes[0].split('*')[0]+'*3'
        parsed=d.figures.read(' | '.join([text,text,end]),key,3)
        assert not parsed['inferred'] and len(parsed['slots'])==2*n+1 and parsed['slots'][-1].b%12==parsed['tonic']
        preview=' '.join(notes[:2])
        a=511013+k*67
        b=a+31
        assert not {a,b}&seeds
        for instrument in ('harpsichord','organ'):
            opts=dict(text=text,key=key,meter=meter,bpm=78,school='continuo',timing='micro',
                      closing='key',instrument=instrument)
            whole=dict(opts,finish=end,passes=2,seed=b)
            lead=dict(opts,finish=preview,passes=1,seed=a)
            repeat=dict(opts,finish=end,passes=1,seed=b)
            for route,jobs in [('whole',[whole]),('stream',[lead,repeat])]:
                panel.append(dict(line=k,width=n,route=route,jobs=jobs))
    assert len(panel)==72 and 'reader' not in sys.modules
    print(freeze(HERE/'frozen.json',dict(plan=sha((HERE/'PLAN.md').read_bytes()),method=sha(Path(__file__).read_bytes()),
        panel=freeze(HERE/'panel.json',panel),sources=sources,earlier=len(past),shapes=shapes)))


if __name__=='__main__':main()
