"""Render only approved, fully automatic performances. Common 8-foot stop."""
import json
from hashlib import sha256
import numpy as np
from listen import RUN,rendered,store,r
from schulenberg import save

OUT=RUN.parent/'micro-06'
ORDER=['45','51c','44','38','312','36']


def read(path):return json.loads(path.read_text())


def takes(uid):
    d=OUT/uid
    selected=read(d/'selected.json')
    earlier=d/str(selected['seed'])
    fresh=read(d/'free/audit.json')
    if not fresh['passed']:
        return [('earlier',earlier)]
    versions=[('free',d/'free')]
    if not fresh['same_as_earlier']:versions.append(('earlier',earlier))
    return versions


def main():
    for uid in ORDER:
        for version,folder in takes(uid):
            p=read(folder/'performance.json')
            audit=read(folder/'audit.json')
            midi=(folder/'piece.mid').read_bytes()
            assert audit['passed'] and sha256(midi).hexdigest()==audit['midi']
            rank=p['registration']['rank']
            p['registration']={'rank':'8','from_event':0}
            path=folder/'listen'
            x=rendered(p,midi)
            level,peak=r.meter(x)
            gain=min(-19.8-level,-2.4-peak)
            x*=10**(gain/20)
            assert np.isfinite(x).all()
            info=store(path,x,mp3=True)
            save(folder/'audio.json',dict(info,original=rank,rendered='8',gain_db=gain,
                midi=audit['midi'],mp3=sha256(path.with_suffix('.mp3').read_bytes()).hexdigest(),
                wav=sha256(path.with_suffix('.wav').read_bytes()).hexdigest()))
            print(uid,version,info,flush=True)


if __name__=='__main__':main()
