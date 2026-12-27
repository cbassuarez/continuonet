"""Isolate the effect of forcing the final tempo map during the paired solver's retries."""
from collections import Counter
import os,sys,json
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r025.returns import echo25
    panel=ROOT/('local/round027/fresh-'+player.name+'.json')
    fresh=json.loads((HERE/'fresh.json').read_bytes())
    assert fresh['player']==player.name and fresh['sha256']==sha256(panel.read_bytes()).hexdigest()
    rows=json.loads(panel.read_bytes())
    scores={}
    totals=Counter()
    unique=set()
    primary={}
    same=0
    for r in rows:
        key=(r['source'],r['event'])
        if key not in unique:
            unique.add(key)
            totals['positions']+=1
            t=r['trials']['full']
            totals[t['status']]+=1
        else:
            assert primary[key]==r['trials']['full']['midi']
            same+=1
        primary[key]=r['trials']['full']['midi']
        if not r.get('unexpected'):
            continue
        sid=r['source']
        if sid not in scores:
            cfg=r['cfg']
            base=reader.chains(**cfg)
            assert sha256(reader.verified27(base)).hexdigest()==sid
            with echo25.matched(base):
                replay=reader.chains(**cfg)
            digest=sha256(reader.verified27(replay)).hexdigest()
            assert base['bass']==replay['bass']
            assert [r['mpb'] for r in base['trajectory']]==[r['mpb'] for r in replay['trajectory']]
            scores[sid]=dict(cfg=cfg,neutral=digest,clock_only=digest!=sid,attempts=0,explained=0,
                             retries=[len(p['fingering']['retries']) for p in (base,replay)])
        s=scores[sid]
        for mode in r['unexpected']:
            trial=r['trials'][mode]
            s['attempts']+=1
            s['explained']+=int(trial['candidate']==s['neutral'])
            if trial['status']=='blocked':
                assert trial['midi']==sid
    result=dict(player=player.name,unique=totals,duplicates=same,neutral=scores,
                attempts=sum(v['attempts'] for v in scores.values()),
                explained=sum(v['explained'] for v in scores.values()))
    # A changed gesture counts only when the neutral paired clock itself has
    # the original assignments, releases and MIDI. Check both panels.
    standard=json.loads((HERE/'standard.json').read_bytes())['comparisons']
    accepted=result['unchanged_neutral']=[]
    for r in [*standard,*rows]:
        sid=r['source']
        if sid in accepted or not any(t['status'] in ('activity','changed') for t in r['trials'].values()):
            continue
        p=reader.chains(**r['cfg'])
        with echo25.matched(p):
            q=reader.chains(**r['cfg'])
        assert reader.verified27(p)==reader.verified27(q)
        assert p['fingering']['assignments']==q['fingering']['assignments']
        assert sha256(reader.verified27(q)).hexdigest()==sid
        accepted.append(sid)
    (HERE/'clockcheck.json').write_text(json.dumps(result,indent=1)+'\n')
    print(totals,same,len(scores),result['explained'],result['attempts'])


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
