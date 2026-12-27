"""Exercise R030 through the local generated bridge, reusing R029's independent audit."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
OLD_DIR=HERE.parents[1]/'round029/edits'
sys.path[:0]=[str(HERE),str(OLD_DIR)]
from material import REPLIES,PINS,OLD,OUT
from run import execute,cases,digest


def samples():
    panel=list(cases())
    yield from (r for r in panel if r[0]=='finish')
    for slot in (2,3):
        for mode in ('rest','solo','tacet','unison'):
            edits=dict(silent=[slot]) if mode=='rest' else dict(hands=[[slot,0,1,mode]])
            yield 'removed',str(slot)+'-'+mode,4,[dict(OLD[7]['first'],**edits)]
    yield from (r for r in panel if r[0]!='finish')


def run():
    tests=list(samples())
    rows={}
    for args in tests:
        REPLIES.clear()
        r=execute(*args)
        key=r['group']+'/'+r['label']
        faults=[(j['seed'],w['event'],w['faults']) for j in r['jobs'] for w in j['moves'] if w['faults'] and not w['directed_edit']]
        print(key,r.get('refused','ok'),[j['mode'] for j in r['jobs']],faults,flush=True)
        r.update(replies=REPLIES[:],faults=faults)
        rows[key]=r
    payload=dict(pins=PINS,inputs=digest(tests),rows=rows)
    (OUT/(PINS['player'][:12]+'.json')).write_text(json.dumps(payload,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    run()
