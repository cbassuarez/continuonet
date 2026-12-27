"""Regenerate all frozen R026 physical proposals through the single R027 entry."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import os,sys,json

HERE=Path(__file__).resolve().parent
T=HERE/'travel'


def read(name):
    return json.loads((T/(name+'.json')).read_bytes())


def confirm(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import keyaudit,reader,play,keybed
    refs=read('confirmed')
    lock=sha256((T/'confirmed.json').read_bytes()).hexdigest()
    result=dict(player=player.name,lock=lock,tests={},moves=[])
    funcs=play.perform,keybed.Bed.commit
    for group in ('pilot','fresh','controls'):
        source=read(group)
        assert lock==source['lock']
        stats=Counter()
        for ask,row in zip(refs[group],source['rows'],strict=True):
            cfg=ask['cfg']
            assert ask['name']==row['name'] and cfg['seed']==row['seed']
            p=reader.chains(**cfg)
            a=reader.verified27(p)
            assert sha256(a).hexdigest()==row['original']
            trial=reader.chains(**cfg,breath=True)
            b=reader.verified27(trial)
            assert sha256(b).hexdigest()==row['result']
            assert not reader.performance(trial)['summary']['physical']['unresolved_exact']
            assert funcs==(play.perform,keybed.Bed.commit)
            stats['verified']+=1
            detail=trial['round024'].get('wait27')
            if not row['changed']:
                assert a==b and not detail and p['fingering']['assignments']==trial['fingering']['assignments']
                continue
            assert a!=b and json.loads(json.dumps(detail))==row['report'][0]
            assert detail['selected'] and detail['source']==row['original']
            event=detail['event']
            assert p['structure']==trial['structure'] and p['registration']==trial['registration']
            notes,tempo,q=keyaudit.decode(a)
            other,speed,resolution=keyaudit.decode(b)
            assert tempo==speed and q==resolution==960
            start=detail['cut']
            end=round(p['bass'][event+1][1]*q)
            def shift(t,h):
                return t+detail['shift_ticks'] if h==2 and start<=t<end else t
            assert sorted((shift(t,h),u,m,h) for t,u,m,h in notes)==other
            def sort(rows):
                return sorted(rows,key=lambda r:(r['tick'],r['end'],r['pitch'],r['track']))
            expected=[dict(r,tick=shift(r['tick'],r['track'])) for r in p['fingering']['assignments']]
            assert sort(expected)==sort(trial['fingering']['assignments'])
            result['moves'].append(dict(group=group,cfg=cfg,name=row['name'],detail=detail,sha256=row['result']))
            stats['moved']+=1
        assert stats['moved']==source['counts']['changed'] and stats['verified']==source['counts']['requests']
        result['tests'][group]=stats
        print(group,stats,flush=True)
    assert len(result['moves'])==5
    for extra in [dict(clauses=[2]),dict(anticipate=False),dict(repeat={'trace':True}),dict(study={'mode':'reference'})]:
        try:
            reader.chains(**cfg,breath=True,**extra)
            raise AssertionError('Mismatched offers combined')
        except ValueError as err:
            assert 'breath' in str(err)
    (HERE/'paths.json').write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':
    confirm(Path(sys.argv[1]).resolve())
