"""Pin ordinary playback and every altered archived reference, including cut hands."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from confirm import confirm,read,save,digest
def load(name):return read(D/(name+'.json'))

def main():
    result=confirm(D,52,['reader.py','r024/strokes/strokes24.py','r030/measured30.py',
               'r047/bass47.py','r052/roll52.py'],'continuonet-ordinary-rolls',3)
    info=result['checkpoint']
    key=info['checkpoint']
    worker=load('worker')
    assert worker['previous']==result['prior'] and worker['priorSession']==read(D.parent/'round051/routes.json')['info']['session']
    takes=load('takes')
    for pair in takes['memoryPairs']:
        a,b=pair['ids']
        assert worker['cases'][a]['archive']==result['prior'] and worker['cases'][b]['archive']==key
        old,new=takes['cases'][a],takes['cases'][b]
        assert new['reference']==old['sha256']
        shifts=takes['changes'][b]['shifts']
        assert not shifts[0] and max(map(abs,shifts))>=35
    guard=load('guard/'+key[:12])
    assert guard['archive']==info['model'] and guard['player']==key
    assert sum(len(guard[k]) for k in ('invalid','typed','request_validation'))==50
    assert guard['script']==digest(D/'guard/check.py') and guard['legacy']==digest(D/'guard/legacy.json')
    transfer=load('transfer/results')
    assert transfer['archive']==info['model'] and not transfer['issues'] and not transfer['explicit_changed']
    assert len(transfer['changed'])==5
    assert not load('transfer/precedence')['issues']
    for r in transfer['held']['scores'].values():assert r['actual']<r['before']
    for grid in load('score').values():
        for r in grid['scores'].values():assert max(r[k] for k in r if k!='original')<r['original']
    test=load('actual')
    assert test['archive']==info['model'] and len(test['measured'])==9 and len(test['regression'])==26
    assert len(load('cells'))==25 and len(load('screen'))==test['total']==304
    for row,old in zip(test['regression'],load('checks')['timing'],strict=True):
        assert (row['group'],row['index'],row['source'],row['target'])==(old['group'],old['index'],old['before'],old['after'])
    save(D,dict(result,timing=transfer['held']['scores'],eligible=25,screen_changed=9,
                  regression_changed=26,changed_history_segments=3))
if __name__=='__main__':main()
