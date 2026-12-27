"""Compare the R029 base, the isolated patch, and a sealed R030 candidate."""
from pathlib import Path
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local/round030/edits'


def read(path):
    return json.loads(path.read_bytes())


def load(player):
    meta=read(player/'r030/manifest.json')
    for k,v in meta['files'].items():
        assert sha256((player/k).read_bytes()).hexdigest()==v
    return meta['sha256'][:12],meta['files']['r029/join29.py']


def joined(rows):
    return [j for r in rows.values() for j in r['jobs']]


def compare(stage,current):
    a='1d47a3183c3d'
    b,s=load(stage)
    c,t=load(current)
    assert s==t, 'Sealed join29.py changed from this staged patch'
    baseline,patch,seal=[read(LOCAL/(name+'.json'))for name in (a,b,c)]
    raw,middle,mixed=[read(LOCAL/(name+'-mixed.json'))for name in (a,b,c)]
    assert baseline['inputs']==patch['inputs']==seal['inputs']
    assert raw['inputs']==middle['inputs']==mixed['inputs']
    assert all(r['pins']['bridge']==seal['pins']['bridge']for r in (baseline,patch,raw,middle,mixed))
    base=baseline['rows']
    applied=patch['rows']
    actual=seal['rows']
    assert base.keys()==applied.keys()==actual.keys()
    unedited=direct=0
    corrupt=[]
    changed=[]
    for k,row in base.items():
        test=actual[k]
        assert row.get('refused')==applied[k].get('refused')==test.get('refused')
        assert test['jobs']==applied[k]['jobs']
        if k.startswith('regular/') or k.endswith('-control'):
            assert row['replies']==applied[k]['replies']
            unedited+=len(row['replies'])
        if k.startswith('removed/'):
            assert row['replies']==applied[k]['replies']
            direct+=len(row['replies'])
        for i,(old,new) in enumerate(zip(row['jobs'],test['jobs'],strict=True)):
            assert not new['issues'] and not new['missed'] and all(new['resolved'])
            assert not any(m['faults'] for m in new['moves'] if not m['directed_edit'])
            was=[m for m in old['moves'] if m['faults'] and not m['directed_edit']]
            if old!=new:
                changed.append([k,i])
            if was:
                ref=actual[k.rsplit('-',1)[0]+'-control']['jobs'][i]
                assert new['source']==ref['source'] and new['mode']==ref['mode']
                assert all(m['held'] and not m['faults'] and not m['source_faults'] for m in new['moves'])
                prior,=was
                restored,=[m for m in new['moves'] if m['join']==prior['join']]
                corrupt.append(dict(sample=k,job=i,seed=new['seed'],faults=prior['faults'],join=prior['join'],
                                    choice=[old['mode'],new['mode']],held=restored['held']))
    assert sorted(v['seed']for v in corrupt)==[284708]*3+[285711]*2
    assert changed==[[k,i]for k,i in changed if k.startswith(('finish/7-','finish/10-'))]
    assert unedited==36 and direct==8
    assert middle['rows']==mixed['rows']
    edited=[]
    for old,new in zip(raw['rows'],mixed['rows'],strict=True):
        assert old['moves'][1]['faults']
        if new['name']=='partial':
            assert 'Seventh reattacked' in new['reason']
            edited.append(dict(edit=new['name'],outcome='refused reattack'))
        else:
            a1,a2=new['moves']
            assert a1['directed_edit'] and a1['faults'] and not a2['directed_edit']
            assert a2['held'] and not a2['faults'] and not a2['source_faults']
            edited.append(dict(edit=new['name'],outcome=new['mode'],second_held=a2['held']))
    jobs=joined(actual)
    return dict(pins=seal['pins'],stage=patch['pins']['player'],base=baseline['pins']['player'],join29=s,
                primary=seal['inputs'],secondary=mixed['inputs'],
                chains=len(actual),complete=sum(r['complete']for r in actual.values()),
                requests=sum(len(r['replies'])for r in actual.values()),accepted=len(jobs),
                declined=[k for k,r in actual.items() if not r['complete']],
                unprojected_byte_parity=unedited,removal_byte_parity=direct,
                isolated_sealed_equal_jobs=len(jobs),changes_from_base=changed,
                contacts=sum(j['contacts']for j in jobs),transfers=sum(j['transfers']for j in jobs),
                arrivals=sum(not m['directed_edit']for j in jobs for m in j['moves']),
                intended_removals=sum(m['directed_edit']for j in jobs for m in j['moves']),
                paid=sum(sum(j['resolved'])for j in jobs),max_drift_s=max(j['drift']for j in jobs),
                fixes=corrupt,additional_reader_checks=edited)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
