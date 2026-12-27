"""Repeat every request without the observation hooks and compare the actual MIDI."""
from pathlib import Path
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe109 import L,D,cases,run,pan
def main(v):
    spec=run.init(v)
    import reader
    actual={}
    for k,c in cases():
        if c['style']!='air':continue
        p=reader.chains(**c)
        reader.verified24(p)
        actual[k]=p['round024']['sha256']
        if len(actual)%24==0:print(len(actual),flush=True)
    run.write(L/f'{v}-normal.json.gz',dict(source=spec['after_sha256'],actual=actual))
    if v=='107':
        spy=json.loads(gzip.decompress((L/'details.json.gz').read_bytes()))
        assert spec['after_sha256']==spy['source']
        assert actual=={r['case']:r['sha']for r in spy['records']}
        print('matched',len(actual),pan.fp(actual))
if __name__=='__main__':main(sys.argv[1])
