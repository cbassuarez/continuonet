"""Check the actual mounted practice return memory against independent bar counts."""
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
from form_test import bridge
from bow_bar_check import exercises,expected,issue


def run(api,cfg,pickup):
    player=api['string_player']
    with patch.object(player,'onset_bar',None):
        before,prior=issue(api,cfg,False)
    # The observer only records bars here. Actual preparation must come
    # from the mounted policy, independently of the test adapter.
    after,actual=issue(api,cfg,False)
    assert actual==expected(cfg,pickup)
    assert all(before[k]==after[k] for k in ('bass','length','join29'))
    assert before['trace']['proposalSHA256']==after['trace']['proposalSHA256']
    if prior==actual:assert before==after
    old,new=[x['trace']['grips'] for x in (before,after)]
    changes=[a['event'] for a,b in zip(old,new,strict=True) if a['echo']!=b['echo']]
    return dict(grips=len(new),wrong=sum(x!=y for x,y in zip(prior,actual,strict=True)),
                echoes=changes,old=before['sha256'],new=after['sha256'])


def continuity(api,cfg,pickup):
    n=sum(cfg['form']['counts'])
    head=' '.join(cfg['text'].replace('|',' ').split()[:2])
    opened=dict(cfg,finish=head,continuation=dict(after=None,keep=n))
    player=api['string_player']
    for old in (True,False):
        with patch.object(player,'onset_bar',None if old else player.onset_bar):
            first,bars=issue(api,opened,False)
        state=first['join29']['after']
        hand=state['body']['stringHand']
        assert ('writtenBowBars' in hand)!=old
        assert [r['bar'] for r in hand['returns']['A']]==([0,0,1,1] if old else [0,2,3,3])
        follow=dict(cfg,continuation=dict(after=state,keep=None))
        second,seen=issue(api,follow,False)
        assert second['join29']['before']==state['digest'] and bars==seen
        if old:
            with patch.object(player,'onset_bar',None):
                assert (second,seen)==issue(api,follow,False)
        else:
            assert seen==expected(cfg,pickup)
        hand['returns']['A'][0]['bar']+=1
        assert 'error' in json.loads(api['realize'](json.dumps(follow)))


if __name__=='__main__':
    assert preview.BOW_BARS and __debug__
    files,meta=preview.snapshot()
    for name in ('bow_bars.py',):
        assert files['practice/'+name]==(preview.STUDY/name).read_bytes()
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=bridge('viol')
    rows=[]
    dest=preview.ROOT/'local/instrument_practice/middle'/meta['session'][:12]
    dest.mkdir(parents=True,exist_ok=True)
    print(dest,meta['session'],flush=True)
    for seed,(name,cfg,pickup) in enumerate(exercises(),73680):
        cfg['seed']=seed
        row=run(api,cfg,pickup)
        print(seed,name,row['wrong'],row['echoes'],row['old']!=row['new'],flush=True)
        rows.append(dict(name=name,seed=seed,**row))
        if name=='stream':continuity(api,cfg,pickup)
    totals=dict(grips=sum(r['grips'] for r in rows),wrong=sum(r['wrong'] for r in rows),
                echoes=sum(len(r['echoes']) for r in rows),changed=sum(r['old']!=r['new'] for r in rows))
    print(totals,flush=True)
    (dest/'bars.json').write_text(json.dumps(dict(session=meta['session'],totals=totals,rows=rows),indent=1)+'\n')
