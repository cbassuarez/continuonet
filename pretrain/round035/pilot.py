"""Try to retain the earlier release in the existing generator, subject to full proof."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import horizon as h
import pin,json
from unittest.mock import patch
def run():
    tasks=list(h.replay.requests())
    pins=h.replay.setup(h.PLAYER,tasks)
    import reader
    from r028 import ground28
    original=ground28.schedule
    results=[]
    for record in json.loads((HERE/'results.json').read_bytes())['cases']:
        index=record['index']
        q=tasks[index]['config']
        base=reader.chains(**q)
        assert h.replay.hash_bytes(reader.verified34(base))==record['baseline']
        log=set()
        with patch.object(ground28,'schedule',lambda p,r:pin.prior(p,r,original,log)):
            result=h.test(q,base,0)
        results.append(dict(index=index,trial=result,offered=sorted(log)))
        print(index,result['selected'],len(log),[r['reason'] for r in result['refusals']],flush=True)
    out=dict(pins=pins,code=h.replay.file(HERE/'pin.py'),cases=results)
    (HERE/'pilot.json').write_text(json.dumps(out,indent=1,default=lambda x:x.item())+'\n')
if __name__=='__main__':run()
