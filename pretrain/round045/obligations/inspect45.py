"""Exposed R044 six-case audit. Hook the native search, never the emitted result."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import sys,json,os
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
LOCAL=ROOT/'local/round045/obligations'
PLAYER=ROOT/'local/round044/player-c54b40fc27ad'
def sha(b):return sha256(b).hexdigest()
def pinned(file,pin):
    raw=(ROOT/file).read_bytes()
    assert sha(raw)==pin
    return raw
JOBS=json.loads(pinned('pretrain/round040/transfer/panel.json','d1d99753ce5e131353ea96f828b742ea571babd0533f10b7a8990ad28310d90e'))
CROSS=list(map(json.loads,pinned('local/round044/player-c54b40fc27ad.jsonl','a57adf34a0849864b49f25450a2d0b57e23dd3e4d9794ed9ef6a88bf37f185ab').splitlines()))
IDX=[r['index'] for r in CROSS if r['group']==40 and r['faults']]
assert IDX==[10,14,41,44,47,77]


def enter():
    assert __debug__ and sys.dont_write_bytecode
    m=json.loads((PLAYER/'r044/manifest.json').read_bytes())
    assert m['sha256']==sha(json.dumps(m['files'],sort_keys=True).encode())
    assert m['sha256'].startswith('c54b40fc27ad')
    for name,h in m['files'].items():assert sha((PLAYER/name).read_bytes())==h
    sys.path.insert(0,str(PLAYER))
    os.chdir(PLAYER)
    return m['sha256']


def motions(p):
    """Return exact directional metadata backed by release and strike on the actual seam."""
    rows=p['fingering']['assignments']
    slots=p['structure']
    m=set()
    for record in p['cadential']['cadences']:
        i,j=record['approach'],record['arrival']
        t=round(960*slots[j]['t'])
        for kind,k,x,y in record['motions']:
            assert slots[i]['voicing'][k]==x and slots[j]['voicing'][k]==y
            assert any(n['track']==2 and n['pitch']==x and n['end']==t for n in rows)
            assert any(n['track']==2 and n['pitch']==y and n['tick']==t for n in rows)
            m.add((i,j,kind,k,x,y,t))
    return m


def verified(p):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    raw=keyaudit.decode(reader.verified44(p))
    rows=p['fingering']['assignments']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert raw[0]==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    return dict(midi=p['round024']['sha256'],hands=fingerprint(rows),
                bass=fingerprint([n for n in rows if n['track']!=2]),clock=fingerprint(raw[1]),
                count=len(rows),marks=sorted(motions(p)),omit=p['round024']['omit'])


def observe(i):
    import reader
    from r028 import ground28
    from r029 import join29
    from r044 import back44
    orig,prior,judge=back44.plan,ground28.reserve,join29.judge
    events=Counter()
    contexts={}
    arrivals={}
    def inspect(e,j,row,protect):
        state=back44._active.get()
        on=state and j in state[0]
        try:return orig(e,j,row,protect)
        except (AssertionError,ValueError) as exc:
            if on:
                y,z=state[0][j]
                root=row['local_pc']
                d=4 if row['degree']=='V' else 3
                x=tuple(m+{0:0,d:5-d,7:3}[(m-root)%12] for m in y)
                layers,edges,_=e.graph
                edge=e.path[:j]+[x,y,z]+e.path[j+3:]
                bad=[]
                for n in range(max(0,j-1),min(j+3,len(edge)-1)):
                    if edge[n] not in layers[n] or edge[n+1] not in layers[n+1]:bad.append([n,'outside'])
                    elif edges[n][layers[n].index(edge[n]),layers[n+1].index(edge[n+1])]<=0:bad.append([n,'edge'])
                contexts[str(j)]=dict(reason=str(exc),focus=[x,y,z],prior=e.path[j-1],next=edge[j+3:j+4],bad=bad)
            raise
    def reserve(e,j,row,protect):
        try:
            held=prior(e,j,row,protect)
            code='ok'
            return held
        except (AssertionError,ValueError) as ex:
            code=str(ex)
            raise
        finally:
            if code!='ok':events['reserve '+str(j)+' '+code]+=1
    def veto(p,*args):
        try:return judge(p,*args)
        except (ValueError,AssertionError) as exc:
            events['judge '+str(exc)]+=1
            for r in p['round024']['details'].get('approaches',[]):
                if not r.get('faults'):continue
                a=r['slot']
                key=str(a)+' '+','.join(r['faults'])
                events[key]+=1
                if key in arrivals:continue
                slots=p['structure'][a:a+2]
                start,at,end=[round(t*960) for t in (slots[0]['t'],slots[1]['t'],slots[1]['t']+slots[1]['d'])]
                notes=[(n['pitch'],n['tick']-at,n['end']-at,n['finger']) for n in p['fingering']['assignments']
                     if n['track']==2 and n['tick']<end and n['end']>start]
                arrivals[key]=dict(voicings=[s['voicing'] for s in slots],span=[start-at,end-at],notes=notes)
            raise
    with patch.object(back44,'plan',inspect),patch.object(ground28,'reserve',reserve),patch.object(join29,'judge',veto):
        p=reader.chains(**JOBS[i]['cfg'])
    tr=p['round024']
    rec=verified(p)
    assert rec['midi']==CROSS[i]['after'] and rec['hands']==CROSS[i]['hands']
    assert tr['rehearsal43']['mode']=='unresolved'
    name=LOCAL/(str(i)+'-rejected.json')
    name.write_text(json.dumps(arrivals,indent=1)+'\n')
    return dict(index=i,source=rec,events=events,contexts=contexts,missing=tr.get('back44',{}).get('directions',[]),
                refusal=tr['rehearsal43']['refusals'],rejected=sha(name.read_bytes()))


if __name__=='__main__':
    LOCAL.mkdir(parents=True,exist_ok=True)
    report=dict(seal=enter(),script=sha(Path(__file__).read_bytes()),cases=[])
    for i in [10,41,77,44,47,14]:
        r=observe(i)
        print(i,r['events'],r['contexts'],[v['reason'][:65] for v in r['refusal']],flush=True)
        report['cases'].append(r)
        (D/'inspection.json').write_text(json.dumps(report,indent=1)+'\n')
