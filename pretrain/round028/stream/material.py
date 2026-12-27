"""Transport capture. Import with the sealed reader's directory as the first CLI argument."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'handoff')]
from panel import freeze
import study as handoff
from study import keyaudit,substitution15,reader,note,fingerprint,decode,MS,PPQ
LOCK='50a1d5753fc6a758a937ed8f7b81be9e5534d24473ef6b92f23d2aad19daf77e'
PANEL=handoff.read(HERE/'frozen.json',LOCK)
assert freeze()==PANEL and PANEL['player']==handoff.meta['sha256']


def capture(config,last):
    try:
        p=reader.chains(**config)
    except reader.NoReading as exc:
        return None,dict(seed=config['seed'],decline=[x['stage'] for x in exc.args[1]])
    assert p['seed']==config['seed'] and p['key']==config['key']
    raw=reader.verified28(p)
    n,tempo,ppq=keyaudit.decode(raw)
    assert ppq==PPQ and keyaudit.scan(n,tempo,ppq)['passed']
    original=p['fingering']['assignments']
    assert substitution15.verify(n,tempo,ppq,original)
    ledger=reader.performance(p)
    trace=p['round024']
    assert ledger['midi']==trace['sha256']
    next_index=config['passes']*len(config['text'].replace('|',' ').split())
    cut=round(PPQ*(p['length'] if last else p['bass'][next_index][1]))
    clock=keyaudit.clock(tempo)
    keep=[]
    dropped=[]
    clipped=[]
    for r in original:
        a,b,m,h=note(r)
        if not last and clock(cut)-clock(a)<=10*MS:
            if a<cut:
                dropped.append([a,m,h])
            continue
        if b>cut:
            clipped.append([m,b-cut,h])
        keep.append(dict(r,end=min(cut,b)))
    local=[(a,t) for a,t in tempo if a<cut]
    d=decode(keep,local)
    failures=[]
    transfers=sum('transfer'in n for n in keep)
    if any(n['transfer']['end']>=n['end'] for n in keep if 'transfer' in n):
        failures.append('cut inside transfer')
    if not keyaudit.scan(*d)['passed']:
        failures.append('segment keys')
    if not substitution15.verify(*d,keep):
        tries=substitution15._options(d[0],clock,MS,local) if transfers else {}
        mismatches=[k for k,r in enumerate(sorted(keep,key=note)) if 'transfer' in r and
                   tries.get(k)!=(r['transfer']['start'],r['transfer']['end'])]
        failures.append('transfer window' if mismatches else 'segment fingers')
    if not failures:
        assert handoff.physical(keep,local)
    info=ledger['summary']['physical']
    approaches=[dict(event=v['event'],degree=v['degree'],faults=v['faults'])
                for v in trace['details'].get('approaches',[]) if v['event']<next_index]
    report=dict(seed=p['seed'],source=trace['sha256'],cut=cut,kept=len(keep),
                left=sum(n['track']!=2 for n in keep),kept_hash=fingerprint(keep),
                clipped=clipped,near_drop=dropped,transfers=transfers,failures=failures,
                approaches=approaches,missing=len(info['missing']),unresolved=info['unresolved_exact'])
    return dict(rows=keep,tempo=local,cut=cut),report


def pair(spec):
    parts=[]
    evidence=dict(name=spec['name'],instrument=spec['first']['instrument'],school=spec['first']['school'])
    for key in ('first','second'):
        material,evidence[key]=capture(spec[key],key=='second')
        parts.append(material)
    return parts,evidence
