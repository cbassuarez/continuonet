"""Build a short four-level audition from issued browser keys in the recorded room."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_compare import LOCAL, SR, pair, take, wav

LEVELS=('sparse','moderate','rich','florid')


def audition(folder,name):
    # Keep the original gain. Only the last 90 ms before each cut fade.
    pieces=[]
    start=0
    cuts=[]
    previous=None
    for k,label in enumerate(LEVELS,1):
        report,audio=take(folder,name+'-'+str(25*k))
        assert report['config']['florid']==k/4 and report['config']['seed']==71111
        cfg={i:x for i,x in report['config'].items() if i!='florid'}
        assert previous is None or previous==cfg
        previous=cfg
        # Stop before the third attack of the bass, including both held figures.
        end=report['bass'][2]
        n=int(end*SR)
        piece=audio[:n].copy()
        fade=round(.09*SR)
        piece[-fade:]*=np.linspace(1,0,fade)[:,None]
        pieces.append(piece)
        cuts.append(dict(setting=label,start=round(start/SR,3),end=round((start+n)/SR,3),
                         source=report['voice']['sha256'],url=report['url'],
                         notes=sum(e['right'] for e in report['opening']['events'][:2])))
        start+=n
        if k<4:
            pause=round(.52*SR)
            pieces.append(np.zeros((pause,2)))
            start+=pause
    file=folder/('four-settings-'+name+'.wav')
    data=wav(np.concatenate(pieces))
    file.write_bytes(data)
    file.with_suffix('.json').write_text(json.dumps(dict(cuts=cuts,
         session=report['session'],sha256=sha256(data).hexdigest()),indent=1)+'\n')
    print(file,[(x['setting'],x['start'],x['notes']) for x in cuts])


if __name__=='__main__':
    control,trial=sys.argv[1:]
    assert __debug__ and all(re.fullmatch('[0-9a-f]{12}',v) for v in (control,trial))
    for piece in ('pedal','leonarda','strozzi'):
        audition(LOCAL/trial,piece)
    for label in ('pedal-50','pedal-75','pedal-100','changing-100-71128'):
        pair(LOCAL/control,LOCAL/trial,label)
