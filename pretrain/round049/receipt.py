"""Recheck the timing distribution, execution, holdout, continuation and listening evidence."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round048'))
from confirm import confirm,read,save,digest

def load(key):return read(D/(key+'.json'))

def main():
    result=confirm(D,49,['reader.py','r024/strokes/strokes24.py','r049/gaps49.json','r049/rise49.py'],
                   'continuonet-rising-rolls',6)
    info=result['checkpoint']
    key=info['checkpoint']
    timing=load('timing')
    choices=load('selection')
    transfer=load('transfer/results')
    guard=load('guard/'+key[:12])
    assert guard['archive']==info['model']==timing['archive']==transfer['candidate']
    assert load('sites')['archive']==load('sweep')['archive']==choices['archive']==info['model']
    original=D.parent/'round048/roll/roll48.json'
    fit=read(D.parents[1]/'local/round049'/info['source']/'r049/gaps49.json')
    assert fit['sha256']==digest(original) and fit['atoms']==read(original)['atoms']
    assert timing['accepted']==134 and timing['potential']==576 and timing['any_host']==13
    assert timing['public']==dict(rise=12,even=9)
    assert choices['trials']==2592 and len(choices['matched'])==9 and len(choices['universal_same_host'])==5
    for scores in choices['scores'].values():
        assert scores['rise']['gaps_ms']<scores['equal_split']['gaps_ms']<scores['even']['gaps_ms']
        assert scores['independent']['gaps_ms']<scores['coupled']['gaps_ms']
        assert scores['all_cells']['gaps_ms']<scores['same_even']['gaps_ms']
    assert not transfer['ordinary_changes'] and not transfer['inconsistent_replays'] and not transfer['violations']
    assert transfer['calls']==108 and len(transfer['matches'])==4
    for mode in ('rise','even'):
        assert guard[mode]['total']==27 and guard[mode]['accepted']==8 and guard[mode]['max_ms']<1
        main=transfer[mode]['main']
        assert main['played']==4 and main['requests']==main['passed']==main['complete']==38
        assert main['identical_idle']==34 and main['support80']==33
    assert load('returns')['pairs']==read(D.parent/'round048/returns.json')['pairs']
    result.update(transfer=transfer['rise']['main'],matched=len(choices['matched']),weights=fit['sha256'])
    save(D,result)
if __name__=='__main__':main()
