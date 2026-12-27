"""Preserve the optional octave's onset like ground28.schedule, before bed.commit."""
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe,keybed
from base import *
def main():
    native=keybed.Bed.commit
    check=legacy06._check
    plans=[]
    def prior(p,midi,uid,log):
        if not plans:plans.append({(x['i'],x['m']):round(x['on']*960) for x in p['actions'] if x['kind']=='cadence-octave'})
        return check(p,midi,uid,log)
    def fixed(bed,events,i,end):
        ev=[(plans[0].get((i,m),a) if hand=='L' and k=='cadence-octave' else a,u,m,hand,k,b)
            for a,u,m,hand,k,b in events]
        return native(bed,ev,i,end)
    perform=reader.chains
    def offer(*args,**kwargs):
        if not plans:
            with patch.object(probe,'native',prior):return perform(*args,**kwargs)
        return perform(*args,**kwargs)
    # First call must be identical to the full historical refusal. The second
    # call captures the previous octave's onset in the precommit wrapper.
    active=[]
    def pinned(bed,events,i,end):
        return fixed(bed,events,i,end) if active else native(bed,events,i,end)
    def request(*args,**kw):
        try:return offer(*args,**kw)
        except reader.NoReading:
            active.append(True)
            raise
    with patch.object(keybed.Bed,'commit',pinned),patch.object(reader,'chains',request):
        row=probe.observe(30,True)
    assert row['final']['lower'] and not row['clock_changes']
    (D/'support.json').write_text(json.dumps(dict(row=row,source=sha(Path(__file__))),indent=1,default=lambda x:x.item())+'\n')
if __name__=='__main__':main()
