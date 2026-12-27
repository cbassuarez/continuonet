"""Controlled fully re-solved ranking comparison. No playing is altered after commitment."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import sys
import json
import os
from check_rank import BANK, HERE, LOCAL, observe


@contextmanager
def control(reference):
    import grips04, play
    clock = [int(x['mpb']) for x in reference['trajectory']]
    contacts = defaultdict(list)
    for n in reference['actions']:
        if n['hand']=='L':
            contacts[n['i']].append((round(n['on']*960),round(n['end']*960),n['m'],'L',n['kind'],True))
    perform, choose = play.perform, grips04.choose

    def matched(*args,**kw):
        if kw.get('clock33') is not None and list(kw['clock33']) != clock:
            raise ValueError('Conflicting prescribed clock')
        return perform(*args,**dict(kw,clock33=clock))

    def propose(p,i,events,quiet):
        planned = choose(p,i,events,quiet)
        return [e for e in planned if e[3]!='L'] + contacts[i]

    with patch.object(play,'perform',matched),patch.object(grips04,'choose',propose):
        yield


def study(cfg, identity):
    import reader
    base = reader.chains(**cfg)
    assert base['round023']['sha256']==identity
    left = observe(base)
    result = dict(original=identity, sham=False)
    with control(base):
        try:
            same = reader.chains(**cfg)
            assert reader.verified23(same)==reader.verified23(base), 'sham'
            result['sham'] = True
            new = reader.chains(**cfg,distribution='ranked')
            right = observe(new)
        except (reader.NoReading,AssertionError) as exc:
            return dict(result,veto='sham' if not result['sham'] else 'performance',reason=str(exc)[:180])
    keys = ('registration','tempo','left')
    errors = [k for k in keys if left[k]!=right[k]]
    for k in ('expanded','key','structure','bass','seed'):
        if base[k]!=new[k]:
            errors.append(k)
    allocation = new['round023']['allocation']
    assert allocation['budget']==base['round023']['allocation']['budget']
    first = min(allocation['added']+allocation['removed'])
    cut = round(960*base['structure'][first]['t'])
    def prefix(output):
        return [(a,min(cut,b),key) for a,b,key,_ in output['right'] if a<cut]
    if prefix(left)!=prefix(right):
        errors.append('prefix')
    if errors:
        return dict(result,veto=','.join(errors))
    return dict(result, matched=new['round023']['sha256'], first=first,
                changed=left['right']!=right['right'], active=left['activity']!=right['activity'],
                attack_count=[len(x['right']) for x in (left,right)])


def examples(player):
    raw = json.loads((LOCAL/'round023'/('ranking-'+player.name+'.json')).read_text())
    for row,source in zip(raw,json.loads(BANK.read_bytes())['results'],strict=True):
        if not row.get('moved'):
            continue
        cfg = {k:v for k,v in source['config'].items() if k not in ('tries','hands','silent')}
        cfg['seed']=row['lottery']['seed']
        yield 'openings',row['prompt'],cfg,row['lottery']['sha256']
    data=json.loads((HERE/'practice/playback.json').read_text())
    for row in data['results']:
        cfg = dict(data['prompts'][row['name']],bpm=data['bpm'],florid=data['florid'],
                   school=row['school'], instrument=row['instrument'],seed=row['seed'])
        yield 'practice',row['name'],cfg,row['arms']['lottery']['sha256']


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    player=cli.parse_args().player.resolve()
    os.chdir(player)
    sys.path.insert(0,str(player))
    tests=[]
    for group,name,cfg,identity in examples(player):
        r = study(cfg,identity)
        tests.append(dict(group=group,name=name,instrument=cfg['instrument'],school=cfg['school'],
                          seed=cfg['seed'],**r))
        if len(tests)%10==0:
            print(len(tests),flush=True)
    report={'model':player.name}
    for group in ('openings','practice'):
        rows=[r for r in tests if r['group']==group]
        report[group]=dict(total=len(rows),sham=sum(r['sham'] for r in rows),
            veto=Counter(r['veto'] for r in rows if 'veto' in r),
            matched=sum('matched' in r for r in rows),changed=sum(bool(r.get('changed')) for r in rows),
            active=sum(bool(r.get('active')) for r in rows))
    print(report)
    (HERE/'controlled_initial.json').write_text(json.dumps(dict(report,tests=tests),indent=2)+'\n')


if __name__=='__main__':
    main()
