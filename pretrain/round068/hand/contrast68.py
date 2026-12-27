"""Keep all R067 seed bins and compare the new archive at the same decisions."""
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import pan,PRE,L,earlier,spec
import draw67
from draw67 import jobs
def header(v):
    return dict(archive=spec(v)['after_sha256'],cases=pan.fp(list(jobs())),method=pan.sha(Path(__file__).read_bytes()),
                parent=draw67.header('067'),engine=pan.sha(Path(pan.__file__).read_bytes()))
def path(v):return L/(spec(v)['source']+'-contrast.json.gz')
def get(v):
    if v=='067':return draw67.get(v)
    data=json.loads(gzip.decompress(path(v).read_bytes()))
    assert data['stamp']==header(v)
    return data['rows']
if __name__=='__main__':
    from unittest.mock import patch
    parent=header('068')
    with patch.object(draw67,'path',path),patch.object(draw67,'header',lambda v:parent):
        draw67.run('068')
