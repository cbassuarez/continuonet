"""Re-run the predeclared R024 control takes. Only emitted ledger contacts count."""
from hashlib import sha256
from pathlib import Path
import json, os, sys
from subprocess import check_output
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'local/round024/samples'
STROKES = HERE.parent/'strokes'


def run():
    import reader, acoustics11, strokes24, panel
    from r024 import ledger24
    results = json.loads((STROKES/'results.json').read_bytes())
    path = ROOT/'local/round024/strokes/panel.json'
    assert sha256(path.read_bytes()).hexdigest()==results['rows_sha256']
    assert '144+j,pitch,80' in Path('record.py').read_text()
    def item(p):
        record = reader.performance(p)
        active = acoustics11.registered(p)
        rows = [[n['pitch'],n['on_ms']/1000,n['off_ms']/1000,int(octave)]
                for n,octave in zip(record['contacts'],active,strict=True)]
        return dict(sha256=record['midi'],registration=record['registration'],notes=rows)
    cases = []
    for sample in json.loads(path.read_bytes())['rows']:
        cfg = panel.config(*sample['id'])
        p = reader.chains(**cfg)
        base = item(p)
        assert sample['source']==base['sha256']
        expected = sample['offers']['redistribute']
        record = dict(id=sample['id'],reference=base)
        if expected['status']=='explicit':
            q = strokes24.apply(p,'redistribute',event=expected['event'])
            assert q['strokes24']['sha256']==expected['sha256']
            new = item(q)
            assert new['registration']==base['registration']
            moved = q['strokes24']['change']
            note = moved['observed']['attacks'][0]
            m = note['pitch']
            after = new['notes'][note['action']]
            before, = [r for r in base['notes'] if r[0]==m and r[2]==after[2]]
            assert before[0]==after[0]==m
            record.update(offer=new,move=dict(event=moved['event'],prior=before,after=after,
                          bass=q['structure'][moved['slot']]['b']))
        cases.append(record)
    return cases


def main():
    sys.path.insert(0,str(STROKES))
    import panel
    OUT.mkdir(parents=True,exist_ok=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    assert sha256(panel.ARCHIVE.read_bytes()).hexdigest()==panel.DIGEST
    with TemporaryDirectory(dir=OUT) as temp:
        folder = Path(temp)
        with ZipFile(panel.ARCHIVE) as z:
            z.extractall(folder)
        manifest = folder/'r024/manifest.json'
        files = {p.relative_to(folder).as_posix():sha256(p.read_bytes()).hexdigest()
                 for p in folder.rglob('*') if p.is_file() and p!=manifest}
        assert files==json.loads(manifest.read_bytes())['files']
        result = check_output([sys.executable,'-IB',str(HERE/'demand.py'),'--inside'],env=env,cwd=temp)
    (OUT/'demand.json').write_bytes(result)
    rows = json.loads(result)
    print(len(rows),'references,',sum(len(r['reference']['notes']) for r in rows),'contacts')
    print('Redistributions',[(r['id'],r['move']['prior'][3],r['move']['after'][3])
                             for r in rows if 'move' in r])


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        sys.path[:0]=[str(Path.cwd()),str(STROKES)]
        print(json.dumps(run(),allow_nan=False))
    else:
        main()
