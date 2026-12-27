"""Capture verified ordinary reader outputs for the same thirteen exposed cases."""
from pathlib import Path
import gzip,json,os,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'failures'))
import trace39 as t
OUT=t.ROOT/'local/round039/guard'
PLAYER=t.ROOT/'local/round039/player-4229d35dfbfe'


def enter():
    assert t.sha(PLAYER.with_suffix('.zip').read_bytes())=='c62a35688a04e33beefb675fbd6d6a41ca64986f73c839c4e99ca72a4f4947e7'
    seal=t.pinned(PLAYER/'r039/manifest.json','b13af1969e87a1ae2ebe23b7b833e21f88d2d422325dafcc98690c39ed95d7fc')
    for file,digest in seal['files'].items():
        assert t.sha((PLAYER/file).read_bytes())==digest
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    assert Path(reader.__file__).parent==PLAYER


def path(version,i):
    return OUT/f'{version}-{i}.json.gz'


def read(version,i):
    def restore(d):
        return {int(k):v for k,v in d.items()} if d and all(k.isdigit() for k in d) else d
    return json.loads(gzip.decompress(path(version,i).read_bytes()),object_hook=restore)


def capture(version):
    assert version in ('38','39') and __debug__
    (t.enter if version=='38' else enter)()
    import reader,keyaudit,substitution15
    OUT.mkdir(parents=True,exist_ok=True)
    for cfg,expected in t.jobs():
        i=expected['index']
        p=reader.chains(**cfg)
        data=reader.verified38(p)
        raw=keyaudit.decode(data)
        assert substitution15.verify(*raw,p['fingering']['assignments'])
        if version=='38':
            assert t.sha(data)==expected['midi']
            for k,v in (('structure',p['structure']),('clock',raw[1]),('fingers',p['fingering']['assignments'])):
                assert t.sha(t.encoded(v))==expected[k]
        path(version,i).write_bytes(gzip.compress(t.encoded(p),compresslevel=3,mtime=0))
        q=read(version,i)
        assert reader.verified38(q)==data
        print(version,i,p['round024']['ground28'].get('continued39'),flush=True)


if __name__=='__main__':
    capture(sys.argv[1])
