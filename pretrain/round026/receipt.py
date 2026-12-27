"""Check the full R026 laboratory against its unique archive, fingerprints and prior readings."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.receipt import load,verify


def main(player):
    result=verify(player,HERE)
    now=load(HERE/'takes.json')['cases']
    previous=load(HERE.parent/'round025/takes.json')['cases']
    assert {k:now[k] for k in previous}==previous
    assert result['saved']==82 and result['worker']==26
    assert result['arrivals']['stress']['fixed26']==8 and result['arrivals']['new']['fixed26']==9
    route=load(HERE/'route.json')
    assert route['session']==result['checkpoint']['session']
    for name,row in route['probes'].items():
        assert row['total']==now[name]['contacts'] and row['scheduled']>=row['expectedThrough']
        assert row['drawn'] and row['organ']==[now[name].get('instrument')=='organ']
        assert (row['round'],row['local'])==((2,3) if name.startswith('return-') else (1,7))
    result['played_links']=list(route['probes'])
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['figures'],result['worker'],result['saved'],result['contrasts'])


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
