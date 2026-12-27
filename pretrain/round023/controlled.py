"""Controlled fully re-solved ranking comparison. No playing is altered after commitment."""
import argparse
from collections import Counter
import matched
from pathlib import Path
import sys
import json
import os
from check_rank import BANK, HERE, LOCAL, observe


def differences(left, right):
    """Require real changed attacks. A new label on the same key and tick is insufficient."""
    def attacks(arm):
        return {(start,key) for start,_,key,_ in arm['right']}
    def active(arm):
        return {(start,key) for _,key,start,_ in arm['activity']}
    def evidence(arm, other):
        delta = active(arm) - attacks(other)
        assert delta <= attacks(arm)
        return [dict(slot=i, key=k, tick=a, kind=kind)
                for i,k,a,kind in arm['activity'] if (a,k) in delta]
    old, new = evidence(left,right), evidence(right,left)
    return dict(active=bool(old or new), removed=len(old), added=len(new),
                first_old=old[0] if old else None, first_new=new[0] if new else None)


def study(cfg, identity):
    import reader
    base, clocks = matched.reference(cfg)
    assert base['round023']['sha256']==identity
    left = observe(base)
    result = dict(original=identity, sham=False)
    result['reference_solves'] = len(clocks)
    try:
        with matched.control(base,clocks) as sham:
            same = reader.chains(**cfg)
            assert reader.verified23(same)==reader.verified23(base), 'sham'
            assert same['registration']==base['registration'], 'registration'
        result.update(sham=True,sham_solves=len(sham))
        with matched.control(base,clocks) as ranked:
            new = reader.chains(**cfg,distribution='ranked')
            right = observe(new)
        result['ranked_solves'] = len(ranked)
    except (reader.NoReading,AssertionError) as exc:
        reason = str(exc)[:180]
        veto = 'sham' if not result['sham'] else 'tempo' if reason.startswith('tempo') else 'performance'
        return dict(result,veto=veto,reason=reason)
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
                changed=left['right']!=right['right'], **differences(left,right),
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
    assert len(tests)==46 and all(t['sham'] for t in tests), 'unfaithful control'
    (HERE/'controlled.json').write_text(json.dumps(dict(report,tests=tests),indent=2)+'\n')


if __name__=='__main__':
    main()
