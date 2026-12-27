"""Play the fixed panel in COMBINED.md and keep all rejected opportunities."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LINES={
 'Cm':'C3 F3 G3:# C3 Bb2 F2:6 Ab2:763 G2:',
 'Gm':'G2 C3 D3:# G2 F2 C3:6 Eb3:763 D3:',
 'Dm':'D3 G3 A2:# D3 C3 G2:6 Bb2:763 A2:',
}


def config(key,quality,seed,florid,instrument='harpsichord'):
    text=LINES[key]+('853' if quality=='v' else '85n3' if key=='Cm' else '85#3')
    return dict(text=' | '.join(k+'*4' for k in text.split()),key=key,meter=4,bpm=80,
                timing='micro',florid=florid,instrument=instrument,seed=seed)


def confirm(p,quality):
    import reader
    t=p['round024']
    data=reader.performance(p)
    row,=t['details']['approaches']
    assert row['degree']==quality and row['primary']==p['key']
    assert data['events'][-1]['destination']['degree']==quality
    assert not data['summary']['physical']['unresolved_exact']
    assert data['events'][-1]['forecast']['phase']=='arrival'
    assert data['events'][-2]['forecast']['phase']=='approach'
    assert data['events'][-3]['forecast']['phase']=='preparation'
    if not row['faults']:
        a,b=data['slots'][-2:]
        m=b['bass']
        assert a['bass']==m+1
        assert any(n['hand']=='R' and (n['pitch']-m)%12==0 and n['start']<b['start']<n['stop']
                   for n in data['contacts'])
        assert sorted(((x-m)%12,y-x) for x,y in zip(a['voicing'],b['voicing']))==[
            (0,0),(5,-1 if quality=='V' else -2),(10,-3)]
    return row['faults']


def main(player,fresh=False):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    summary=Counter()
    outcomes=[]
    for key in LINES:
        for quality in ('V','v'):
            for instrument in ('harpsichord','organ'):
                for seed in (range(25171,25179) if fresh else range(24961,24969)):
                    cfg=config(key,quality,seed,seed%2,instrument)
                    if fresh:
                        line=cfg['text'].replace('*4','*3').split(' | ')
                        line[:2]=[line[0].replace('*3',':53*1.5')+' '+line[1].replace('*3','*1.5')]
                        cfg.update(text=' | '.join(line),meter='3/4',bpm=92)
                    r=dict(key=key,quality=quality,seed=seed,instrument=instrument)
                    outcomes.append(r)
                    try:
                        p=reader.chains(**cfg)
                    except reader.NoReading as exc:
                        r['declined']=[e['stage'] for e in exc.args[1]]
                        summary['no_reading']+=1
                        continue
                    summary['accepted']+=1
                    faults=confirm(p,quality)
                    r['faults']=faults
                    r['sha256']=sha256(reader.verified24(p)).hexdigest()
                    audit=p['round024'].get('arrival24')
                    if p['round024'].get('coverage24'):
                        r['suppressed']=p['round024']['coverage24']['suppressed']
                        summary['coverage_corrections']+=1
                    if p['round024'].get('reserved24'):
                        assert not faults and not audit
                        r['reserved']=p['round024']['reserved24']['previous']['weak']
                        summary['reserved']+=1
                    elif audit:
                        r['attempt']=audit
                        if audit.get('suppressed'):
                            summary['withdrawal']+=1
                        summary['attempt']+=1
                        assert bool(faults)==('declined' in audit)
                        assert (audit['source']==r['sha256'])==bool(faults)
                        summary['declined_change' if faults else 'improved']+=1
                    else:
                        assert not faults
                        summary['already_valid']+=1
            print(key,quality,summary,flush=True)
    demos=[]
    for seed,florid in ([] if fresh else [(24378,1),(24515,0),(24822,1)]):
        for quality in ('V','v'):
            cfg=config('Cm',quality,seed,florid)
            ordinary=reader.chains(**cfg)
            planned=reader.chains(**cfg,clauses=[4,6])
            shifted=reader.performance(planned)
            base=reader.performance(ordinary)
            assert shifted['tempo']==base['tempo']
            assert shifted['registration']==base['registration']
            def left(doc):
                return [(n['pitch'],n['start'],n['stop'])for n in doc['contacts'] if n['hand']=='L']
            assert left(shifted)==left(base)
            row=planned['round024']['phrasing'][0]
            physical=shifted['joins'][3]['R']
            actual=sorted({n['pitch'] for n in shifted['contacts'] if n['hand']=='R' and n['event']==4})
            demos.append(dict(seed=seed,quality=quality,ordinary=confirm(ordinary,quality),
                planned=confirm(planned,quality),motion=row['selected'],sound=row.get('joint'),
                after=physical['after'],gap=physical['gap_ms'],all_attacked=actual,
                reference=base['midi'],sha256=shifted['midi']))
    print([(d['seed'],d['quality'],d['ordinary'],d['planned'],d['motion']) for d in demos])
    label='arrivals_fresh' if fresh else 'arrivals'
    dest=ROOT/'local/round024'/(label+'-'+player.name+'.json')
    dest.write_text(json.dumps(outcomes,indent=2)+'\n')
    report=dict(model=player.name,summary=summary,examples=demos,
                failures=[r for r in outcomes if r.get('faults') or 'declined' in r],
                panel_sha=sha256(dest.read_bytes()).hexdigest())
    (HERE/(label+'.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),'--fresh' in sys.argv)
