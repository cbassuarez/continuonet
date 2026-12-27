"""Drive the existing locked trial with the R056 candidate, save a private capture."""
from pathlib import Path
import gzip,json,sys,zipfile
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round056/trials'
OLD=ROOT/'pretrain/round055/trials'
PREV='player-f064816d40a2'
sys.path.insert(0,str(OLD))
import run55
from run55 import run54,sha
def info():
    check=run54.check
    for p,h in run55.PINS.items():check(p,h)
    for p,h in {'run55.py':'13b73c74b1b8b55759c2004ea483801e5efe74690ffcc11ae8cbb83431130a90',
                'audit55.py':'3fca32d19031b16bfebecc6df88fdfaeb796c21cb9a6ce404b3ee0368593225c',
                'boundaries.py':'8dc8127c39062d0ae9e486c8fb7dfd9d474e6b782fb6992954bfc258e7d83dac',
                PREV+'.json':'268aa17e3fd041285847f45c722a5bbe287a9dac818b386529427105cc6fe09c'}.items():
        check(OLD/p,h)
    meta=json.loads(check(D.parent/'candidate.json','29c759fd0b3660eaf6cc1d8b492cfb48737729b9087a91b88405f4e977882c87'))
    ref=json.loads((OLD/(PREV+'.json')).read_bytes())
    assert ref['archive']==meta['parent']
    old=gzip.decompress((ROOT/'local/round055/trials'/(PREV+'.json.gz')).read_bytes())
    assert sha(old)==ref['capture']
    player=OUT.parent/meta['source']
    raw=check(player.with_suffix('.zip'),meta['after_sha256'])
    assert len(raw)==meta['size']
    with zipfile.ZipFile(player.with_suffix('.zip')) as z:
        idx='r056/manifest.json'
        header=json.loads(z.read(idx))
        assert header['parent_zip']==meta['parent'] and header['sha256']==meta['checkpoint']
        assert header['entry']=='reader.round056' and header['sha256']==run54.fp(header['files'])
        assert len(z.namelist())==meta['files'] and set(z.namelist())==set(header['files'])|{idx}
        for key in z.namelist():
            assert (player/key).read_bytes()==z.read(key)
    return json.loads(old),player,meta
def main():
    old,player,meta=info()
    assert len(old['rows'])==318 and old['lock']==run54.PIN
    sys.argv=[__file__,str(player),meta['after_sha256']]
    run54.OUT=OUT
    run54.main()
    import reader
    assert reader.chains is reader.round056 and reader.verified54 is reader.verified56
if __name__=='__main__':main()
