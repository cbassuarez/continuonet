"""The third projection disagrees with the turn's first witness. Never publish that turn."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stream
from common import *

def main(path):
    key=init(path)
    import reader,keyaudit
    from r031 import commit31
    stream.reader=reader
    stream.keyaudit=keyaudit
    cfg,slot=cases['small']
    nested=[]
    observations=[]
    def volatile(p):
        t=p['round024'].get('pince',{}).get('status','plain')
        observations.append(t)
        if t=='explicit' and observations.count('explicit')==1:
            # Enter a separate whole request while an outer cut is in force.
            current=commit31._window.get()
            assert current[0]==3 and current[1] is volatile
            inner=reader.chains(**cfg,pince={'event':slot})
            nested.append(describe(inner))
            assert nested[0]['status']=='explicit' and commit31._window.get()==current
        return stream.project(p,'drop-return' if observations.count('explicit')>=2 else 'raw')
    plain=reader.chains(**cfg,continuation={'keep':3})
    target=reader.chains(**cfg,continuation={'keep':3},projection=volatile,pince={'event':slot})
    assert observations.count('explicit')==2
    assert commit31._window.get()==(None,None)
    assert describe(target)['status']=='declined' and token(target)==token(plain)
    assert target['fingering']==plain['fingering'] and target['actions']==plain['actions']
    log=target['round024']['pince']
    assert 'event' not in log and 'fingers' not in log
    valid=reader.chains(**cfg,pince={'event':slot})
    assert [describe(valid)]==nested
    evidence=dict(seal=key,script=sha(Path(__file__).read_bytes()),observations=observations,nested=nested,
                  fallback=describe(target),reason=log['reason'],exact_plain=True)
    (D/(key[:12]+'-reentry.json')).write_text(json.dumps(evidence,indent=1)+'\n')
    print(evidence)
if __name__=='__main__':main(sys.argv[1])
