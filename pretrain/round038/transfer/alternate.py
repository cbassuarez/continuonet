"""One post hoc matched-pair regression using the alternative eligible R037 route in row 19."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tuning import PLAYER,HERE,init,verify,digest,checked,save,reference
from study import frozen,LOCAL,fingerprint
from validate import OBS


def main():
    archive=PLAYER.with_suffix('.zip')
    checked(archive,'782938bdeb41d9b4dfa7d118158bf5b725aef2a4eae5547788a2d6f9babbe669')
    old=json.loads(checked(LOCAL/'observations.json',OBS))['results'][19]
    cfg=frozen()[19]['cfg']
    request=dict(cfg,answer=dict(slot=11,rank='fixed'))
    goal=old['slots'][1]['attempts'][0]
    assert goal['adjacent'] and goal['notes'][1][2]==60
    init(PLAYER)
    import reader
    baseline=reader.chains(**cfg)
    proposal=reader.chains(**request)
    src,x,before=verify(baseline)
    dst,y,after=verify(proposal)
    assert src==old['midi'] and dst==goal['midi']
    assert fingerprint(proposal['fingering']['assignments'])==goal['assignments']
    assert x[1:]==y[1:] and before.items()<=after.items()
    assert [list(n[:3]) for n in sorted(set(y[0])-set(x[0]))]==goal['notes']
    assert set(after)-set(before)=={60} and not any(m==60 for a,b,m,h in x[0])
    assert sum(m==60 for a,b,m,h in y[0])==1
    out=dict(script=digest(Path(__file__).read_bytes()),verification=digest((HERE/'tuning.py').read_bytes()),
             archive=digest(archive.read_bytes()),request=request,trial_index=21,panel_index=19,
             base=src,answer=dst,held=old['slots'][1]['held'],route=goal['notes'],
             fingers=goal['fingers'],added=60,expected_hz=reference(60),actual_hz=after[60])
    save(HERE/'alternate.json',out)
    print(out)


if __name__=='__main__':
    main()
