"""Verify every R025 stress case and R026 intervention through the packaged reader."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,os,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'round025'))
sys.path.insert(0,str(HERE.parent))
from round042 import regression as memory
from unittest.mock import patch
prior=memory.prior
binddir=HERE.parent/'round026'


def binds(group):
    return json.loads((binddir/'binds'/(group+'.json')).read_bytes())


def check(player,report=HERE):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert reader.chains is getattr(reader,report.name)
    assert reader.chains is reader.round026 is reader.round025 and reader.verified26 is reader.verified25
    summary={}
    changes=[]
    def run(name,cfg,degree,match=None):
        p=reader.chains(**cfg)
        info=p['round024']
        assert info['model']=='R'+report.name[-3:]
        data=reader.performance(p)
        assert not data['summary']['physical']['unresolved_exact']
        if degree:
            assert not prior.confirm(p,degree)
        result=summary.setdefault(name,Counter())
        result['played']+=1
        proof=info.get('binds26')
        if 'anticipate25' in info:
            result['flight25']+=1
        if proof:
            assert proof['selected'] and (proof['replayed'] or proof['shifted'])
            result['fixed26']+=1
            result['assignments']+=proof['pinned']
            result['delays']+=int(bool(proof['shifted']))
        log=p.get('strokes24',{})
        reference=data['midi']
        if log.get('automatic52'):
            from r024.strokes import strokes24
            assert log['applied'] and log['mode']=='rise'
            assert sha256(strokes24.verify(p)).hexdigest()==data['midi']
            reference=log['reference']
            assert reference!=data['midi']
            changes.append(dict(group=name,index=result['played']-1,request=cfg,
                 before=reference,after=data['midi'],event=log['change']['event']))
        if match:
            assert reference==match['result']
            if proof:
                assert proof['source']==match['original']
                assert json.loads(json.dumps(proof))==match['report'][0]
        return data['midi']
    frozen=binds('frozen')
    special={}
    for label in ('development','new','controls'):
        group=binds(label)
        assert group['frozen']==sha256((binddir/'binds/frozen.json').read_bytes()).hexdigest()
        for req,row in zip(frozen[label],group['results'],strict=True):
            if label=='development':
                special[row['original']]=row
            else:
                run(label,req['cfg'],req.get('degree'),row)
        print(label,summary.get(label),flush=True)
    assert len(special)==8
    for req,row in zip(prior.read('stress/frozen.json')['requests'],prior.read('stress/results.json')['results'],strict=True):
        run('stress',req['cfg'],req['degree'],special.get(row['result'],row))
    assert summary['stress']['fixed26']==8 and summary['stress']['flight25']==22
    assert summary['new']['fixed26']==9 and summary['controls']['fixed26']==0
    for cfg,degree in prior.development():
        run('short',cfg,degree)
    assert summary['short']['flight25']==7 and not summary['short']['fixed26']
    result=dict(archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),
                model=player.name,panels=summary,returns=prior.returns(),timing=changes)
    (report/'checks.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result)


if __name__=='__main__':
    memory.returns=prior.returns
    with patch.object(memory,'D',HERE),patch.object(prior,'returns',memory.exercise):
        check(Path(sys.argv[1]).resolve())
