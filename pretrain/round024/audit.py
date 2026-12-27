"""Rebuild each ledger from the actual archive. Write compact, private records by content."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local'
BANK=LOCAL/'round023/validation/50e43788b5e3-full-modes.json'


def repertoire():
    major='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2'
    join='C3*4 | F3*4 | G3*4 | C3*4 | A2*4 | D3*4 | G2*4 | C3*4'
    six='A2*1.5 C3*1.5 | D3*1.5 F3:6*1.5 | E3:54-5#3*3 | A2*3'
    for name,text,extra in [
        ('seventh-major',major,{}), ('seventh-minor',major.replace('85n3','853'),{}),
        ('sixth312','E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',dict(key='Bm',meter=3)),
        ('suspension','C3*2 F3*2 | D3:6*2 G2:54-53*2 | C3*4',dict(key='C',seed=240412)),
        ('simple',six,dict(key='Am',meter='3/4',bpm=78,instrument='organ')),
        ('compound',six,dict(key='Am',meter='6/8',bpm=78,instrument='organ')),
        ('clause',join,dict(key='C',seed=3,bpm=80,study=dict(mode='choose',event=4))),
        ('stretched','C2*2 D4*2 | B2:6*2 G3*2 | C3*4',dict(key='C',seed=240413)),
        ('florid','F3*4 | Bb2*2 D3:6*2 | C3:54-53*4 | F2*4',
             dict(key='F',seed=240414,school='couperin')),
        ('ground','Bb2*3 | D3:6*1.5 Eb3*1.5 | G2*1.5 Eb3*1.5 | F3:54-53*3',
             dict(finish='Bb2:53*3',key='Bb',meter=3,passes=7,bpm=94,seed=131011,school='couperin'))]:
        cfg=dict(text=text,key='Cm',meter=4,passes=1,seed=71102,bpm=76,timing='micro')
        yield name,{**cfg,**extra}


def cases():
    for row in json.loads(BANK.read_bytes())['rows']:
        yield row['panel'],row['label'],row['config'],row['tries'],row['out']
    for name,cfg in repertoire():
        yield 'repertoire',name,cfg,1,None


def stats(name,p,doc):
    from r024.ledger24 import canonical
    import reader
    t=p['round024']
    events=doc['events']
    assert doc['midi']==sha256(reader.verified24(p)).hexdigest()
    assert doc['primary']==p['key'] and len(events)==len(p['bass'])
    assert len(doc['contacts'])==len(p['actions'])
    for q,r in zip(doc['contacts'],p['actions'],strict=True):
        assert q['physical']['pitch']==r['m'] and q['physical']['hand']==r['hand']
        assert q['physical']['finger'] in range(1,6)
        assert q['stop']>q['start'] and q['off_ms']>q['on_ms']
    assert all(row['memory']['prior'] is None or row['memory']['prior']<row['event'] for row in events)
    assert len(doc['joins'])==len(events)-1 and events[-1]['meter']['boundary_after']=='stop'
    assert all(r['primary']==p['key'] for r in events)
    if name in ('seventh-major','seventh-minor','sixth312'):
        destination=events[-1]['destination']
        assert destination['degree']==('v' if name=='seventh-minor' else 'V') and not destination['faults']
        if name.startswith('seventh'):
            assert destination['primary']=='Cm' and events[-1]['pitch']==43
            boundary=events[-1]['tick']
            assert any(n['start']<boundary<n['stop'] and n['pitch']==79 for n in doc['contacts'])
            assert {r['pitch']%12 for r in doc['contacts'] if r['stop']>boundary and r['hand']=='R'} >= {
                7,2,11 if name=='seventh-major' else 10}
    if name in ('simple','compound'):
        assert all(e['meter']['group']==('simple_triple' if name=='simple' else 'compound_duple') for e in events)
    if name=='ground':
        assert sum(e['meter']['boundary_after']=='turnaround' for e in events)>=6
    if name=='clause':
        assert events[4]['boundary']=='marked'
        attempts=t['details']['attempts']
        assert all('declined' in r or r['guard']['passed'] and r['guard']['same_fingers'] for r in attempts.values())
    if name=='seventh-major':
        for row,k,value in [(p['fingering']['assignments'][0],'finger',42),
                            (p['actions'][0],'kind','tampered'),(p['actions'][0],'m',0),
                            (p['structure'][1],'beat',99)]:
            old=row[k]
            row[k]=value
            try:
                reader.verified24(p)
            except ValueError:
                pass
            else:
                raise AssertionError('Mutation accepted')
            finally:
                row[k]=old
    return canonical(doc)


def audit(player):
    import reader
    from r024.ledger24 import canonical
    assert reader.chains is reader.continuo is reader.round023 is reader.round024
    out=LOCAL/'round024'/('ledger-'+player.name)
    out.mkdir(exist_ok=True)
    listing=[]
    physical,labels=Counter(),Counter()
    ledger_time=solve_time=0
    for panel,name,cfg,tries,expected in cases():
        row=dict(panel=panel,name=name,declined=[])
        listing.append(row)
        for retry in range(tries):
            call=dict(cfg,seed=cfg['seed']+retry)
            try:
                then=perf_counter()
                p=reader.round024(**call)
                solve_time+=perf_counter()-then
                break
            except reader.NoReading as exc:
                row['declined'].append([a['stage'] for a in exc.args[1]])
        else:
            print('decline',panel,name,row['declined'],flush=True)
            continue
        then=perf_counter()
        doc=reader.performance(p)
        ledger_time+=perf_counter()-then
        payload=stats(name,p,doc)
        assert sha256(payload).digest()==sha256(canonical(doc)).digest()
        index=sha256(payload).hexdigest()
        path=out/(index+'.json.gz')
        if path.exists():
            assert gzip.decompress(path.read_bytes())==payload
        else:
            path.write_bytes(gzip.compress(payload,compresslevel=3,mtime=0))
        t=p['round024']
        a=doc['summary']['physical']
        row.update(seed=p['seed'],sha256=doc['midi'],ledger=index,mode=t['mode'],
                   clauses=doc['summary']['clauses'],events=len(doc['events']),
                   slots=len(doc['slots']),contacts=len(doc['contacts']))
        import record
        row['seconds']=record.clock(p)[1](p['length'])
        if 'coverage24' in t:
            row['coverage']=t['coverage24']['suppressed']
        if expected:
            row['unchanged']=doc['midi']==expected['sha256']
            if expected['seed']!=p['seed']:
                assert 'coverage' in row and p['seed']==cfg['seed']
            elif not row['unchanged']:
                assert t['mode'] in ('shift','thin','breath','choose','cross')
        if t['mode'] in ('shift','thin','breath','choose','cross'):
            row['travel']={arm:r.get('guard',{}).get('errors',r.get('declined',[]))
                           for arm,r in t['details']['attempts'].items()}
            row['selected']=t['details']['selected']
        physical.update({k:a[k] for k in ('contacts','transfers','joins','held_inner','moving_inner','unresolved_exact')})
        labels.update(doc['summary']['attribution'])
        if len(listing)%40==0:
            print(len(listing),physical,flush=True)
    saved=listing[:175]
    passed=[r for r in listing if 'sha256' in r]
    summary=dict(model=player.name,archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),
        source=sha256(BANK.read_bytes()).hexdigest(),requests=len(listing),passed=len(passed),
        distinct_midi=len({r['sha256'] for r in passed}),distinct_records=len({r['ledger'] for r in passed}),
        unchanged=sum(bool(r.get('unchanged')) for r in saved),
        differences=[r['name'] for r in saved if r.get('unchanged') is False],
        physical=dict(physical),voices=dict(labels),repertoire=listing[175:],
        travel=[r for r in saved if 'travel' in r])
    (out/'index.json').write_text(json.dumps(dict(summary=summary,rows=listing,seconds=dict(
        solve=solve_time,ledger=ledger_time)),indent=2)+'\n')
    (HERE/'checks.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['passed'],summary['differences'],physical,labels,solve_time,ledger_time)
    assert all('sha256' in r for r in saved)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    player=cli.parse_args().player.resolve()
    os.chdir(player)
    sys.path.insert(0,str(player))
    audit(player)
