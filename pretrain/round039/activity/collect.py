"""Two isolated archive runs on the eight exposed ordinary changes only."""
from pathlib import Path
import sys,json,gzip
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'guard'))
import capture as c
t=c.t
WORK=t.ROOT/'local/round039'
OUT=WORK/'activity'


def inputs():
    return (t.pinned(HERE.parent/'replay.json','410cbc9d0c9ff7336ebeed4b0ae6152dfd3031294304a0bbf83c420bd981252d'),
            t.pinned(HERE.parent/'transfer/results.json','711b509027f21843bed7e234f6cdb440b108e777c2333571bef38bfa00a22034'))


def go(v):
    assert __debug__ and v in ('38','39')
    (t.enter if v=='38' else c.enter)()
    import reader,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    source,_=inputs()
    player=t.PLAYER if v=='38' else c.PLAYER
    actual=t.pinned(WORK/f'replay-{player.name}.json',source['pins'][player.name])
    book={}
    for name,sha in source['panel'].items():
        d=t.pinned(HERE.parents[1]/name,sha)
        book[name[:8]]=d if isinstance(d,list) else d['test']
    out=[]
    for change in source['changed']:
        name,i=change['panel'],change['index']
        old,=[r for r in actual['rows'] if r['panel']==name and r['index']==i]
        job=book[name][i]
        p=reader.chains(**job['cfg'])
        midi=reader.verified38(p)
        notes,tempo,ppq=keyaudit.decode(midi)
        state=p['round024']
        assert ppq==960 and t.sha(midi)==old['midi']
        assignments=p['fingering']['assignments']
        assert fingerprint(assignments)==old['fingers'] and substitution15.verify(notes,tempo,ppq,assignments)
        assert fingerprint(tempo)==old['clock']
        assert state['ground28'].get('continued39')==old['hold']
        out.append(dict(index=i,panel=name,design=job['design'],degree=job['degree'],instrument=p['instrument'],
                        midi=t.sha(midi),assignments=assignments,clock=tempo,notes=notes,
                        actions=p['actions'],structure=p['structure'],ground=state['ground28'],
                        details=state['details']['approaches'],omit=state['omit'],
                        checks={r['slot']:r['issues'] for r in old['joins']}))
        print(v,name,i,'ok',flush=True)
    assert len(out)==8
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/f'{v}.json.gz').write_bytes(gzip.compress(t.encoded(out),mtime=0))


if __name__=='__main__':
    go(sys.argv[1])
