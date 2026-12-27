"""Verify whole, streamed, interrupted and played comparisons against both workers."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round048'))
from confirm import confirm,read,save,digest

def load(key):return read(D/(key+'.json'))

def main():
    result=confirm(D,51,['reader.py','r024/strokes/strokes24.py','r030/measured30.py',
                'r042/memory42.py','r047/bass47.py','r051/ground51.py'],'continuonet-grounds',3)
    info=result['checkpoint']
    key=info['checkpoint']
    assert info['styleInput']=='characterOf.genre' and info['singlePassFinish']
    assert load('returns')['pairs']==read(D.parent/'round050/returns.json')['pairs']
    worker=load('worker')
    assert worker['previous']==result['prior'] and worker['priorSession']==read(D.parent/'round050/routes.json')['info']['session']
    takes=load('takes')
    for pair in takes['memoryPairs']:
        a,b=pair['ids']
        assert worker['cases'][a]['archive']==result['prior'] and worker['cases'][b]['archive']==key
        old,new=takes['cases'][a],takes['cases'][b]
        assert new['memory']['reference']==old['sha256']
        assert new['memory']['status']=='accepted' and new['memory']['event']==pair['event']
        controls=new['controls']
        assert all(controls[k]==new['memory']['before'] for k in ('timing','recent','prior-muted'))
        assert controls['cue-muted']==new['memory']['after']
    grid=load('results')
    rows=grid['rows']
    assert len(rows)==512 and all(r.get('midi') for r in rows)
    assert len([r for r in rows if r.get('sites')])==225 and sum(r['sites'] for r in rows)==356
    assert sum(r['changed'] for r in rows)==40
    wins=[r for r in rows if r.get('status')=='accepted']
    assert len(wins)==6 and all(r['without']['played']==r['before'] and r['after']!=r['before'] for r in wins)
    for mode,n in [('recent',0),('timing',0),('prior-muted',1),('cue-muted',6)]:
        assert sum(r[mode]['played']==r['after'] for r in wins)==n
    guard=load('guard/'+key[:12])
    assert guard['zip']==info['model'] and guard['tamper']=='rejected'
    assert len(guard['invalid'])==33 and all('accepted' not in v for v in guard['invalid'].values())
    for name,sha in guard['checks'].items():
        if (D/'guard'/name).exists():assert digest(D/'guard'/name)==sha
    held=load('transfer/player-'+key[:12]+'-pairs')
    assert held['archive']==info['model'] and held['totals']['paired']==72 and not held['issues']
    assert held['totals']['changed_notes']==1 and held['new_lengths']['offered']==71
    for mode,r in load('cue').items():
        assert not r['changed'] and (mode in ('original','off') or r['status']=='declined')
    trial=load('performed/results')
    assert trial['zip']==info['model']
    assert sum(r['verified_winners'] for r in trial['discovery']['by_event'].values())==4
    sound=load('voices/sound')
    assert sound['checkpoint']==key and not sound['errors']
    assert [p['identicalIntervening'] for p in sound['pairs']]==[33,38]
    recording=sound['files']['continuonet-played-returns']
    assert digest(D.parents[1]/'local/round051/voices/continuonet-played-returns.wav')==recording['sha256']
    assert sum(not k['equal_digest'] for v in load('voices/validation').values() for k in v)==4
    save(D,dict(result,performed=recording,grid=grid['summary']['0'],transfer=held['totals']))
if __name__=='__main__':main()
