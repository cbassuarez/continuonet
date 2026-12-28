"""Trace only the hand that really played, with each proposed overlap kept separately."""
from pathlib import Path
import sys,gzip,json
from contextlib import nullcontext
from collections import Counter
from unittest.mock import patch
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/'round159'),str(P/'round153')]
from space159 import source,packet,recorded
from audit153 import read,run,verify,digest

def path(v,arm):return L/f'round{v}/carried-{arm}.json.gz'
def pin(v):return json.loads((P/f'round{v}/candidate.json').read_bytes())['after_sha256']

def collect(v,arm):
    old=recorded('158')
    cert=run.init(v)
    import reader,keyaudit
    from r160 import carry160
    rows={}
    context=nullcontext()
    if arm=='off':context=patch.object(carry160,'wishes',return_value={})
    elif arm!='on':raise ValueError(arm)
    with context:
        for n,c in source():
            wishes=[];trial=[]
            plans=carry160.wishes
            accept=carry160.preserve
            def watch(piece):
                z=plans(piece)
                wishes.append(z)
                return z
            def after(*args):
                a,b=args[1:3]
                u={(x['tick'],x['pitch'],x['track']):x['finger']for x in a['fingering']['assignments']}
                changes=[[x['tick'],x['pitch'],x['track'],u.get((x['tick'],x['pitch'],x['track'])),x['finger']]
                  for x in b['fingering']['assignments']if u.get((x['tick'],x['pitch'],x['track']))!=x['finger']]
                trial.append(changes)
                return accept(*args)
            with patch.object(carry160,'wishes',watch),patch.object(carry160,'preserve',after):
                p=reader.chains(**c)
            assert not carry160._pending.get()
            assert len(wishes)<=2 and len(trial)<=1
            if len(wishes)==2:assert wishes[0]==wishes[1]
            m=verify(p,c)['midi']
            assert p['seed']==c['seed']
            notes,tempo,_=keyaudit.decode(reader.verified24(p))
            slots=packet(p,notes,tempo)
            if arm=='off':assert old[n]['midi']==m
            flags=p['round024'].get('performance54',{}).get('attempts',[])
            row=dict(midi=m,slots=slots,wishes=wishes[0]if wishes else {},swaps=trial[0]if trial else [],
                     clock=digest(tempo),lower=digest([z for z in notes if z[3]!=2]),
                     failures=[q for q in flags if q.startswith('carry')])
            rows[n]=row
            if len(rows)%20==0:print(v,arm,len(rows),flush=True)
    run.write(path(v,arm),dict(inputs=digest(source()),archive=cert['after_sha256'],rows=rows))

def fetch(v,arm):
    obj=json.loads(gzip.decompress(path(v,arm).read_bytes()))
    assert obj['inputs']==digest(source())and obj['archive']==pin(v)
    return obj['rows']
if __name__=='__main__':collect(*sys.argv[1:])
