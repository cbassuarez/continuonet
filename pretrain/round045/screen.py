"""Development only. Untouched performance and hand, no test panel read."""
import os,sys,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inventory as inv
D,L=inv.D,inv.L
def run(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit
    from r045 import turn45
    from r038.answer38 import Decline
    ct=Counter()
    items=[]
    for pair in inv.pairs():
        p=pair['final']
        if not p['round024']['ground28'].get('selected'):continue
        raw=keyaudit.decode(pair['final_midi'])
        opts=turn45.offers(pair['source'],p,raw)
        if not opts:continue
        ct['readings']+=1
        for g,route in opts:
            ct['options']+=1
            try:chosen,details=turn45.fit(p,raw,g,route)
            except Decline as e:ct[str(e)]+=1; continue
            ct['first fit']+=1
            ct['adjacent']+=int(details['adjacent'])
            ct['outward']+=int(details['fingers'][0]!=details['fingers'][2])
            items.append(dict(panel=pair['panel'],index=pair['index'],slot=g.slot,**details))
            break
    print(ct,items[:2])
    (D/'screen.json').write_text(json.dumps(dict(counts=ct,items=items),indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
