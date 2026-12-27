"""Compare direct model calls to the unmodified interface contract and prior accepted studies."""
import argparse
import json
import os
from pathlib import Path
import sys
from hashlib import sha256
import zipfile
import tempfile
import subprocess


def confirm(prior, samples):
    import reader, bridge, assess10
    assert reader.chains is reader.continuo is reader.round023
    ct = 0
    def take(cfg):
        p = reader.round023(**cfg)
        assert p['right']=='ornaments' and p['mr06']['mode']=='free' and p['mr09']['policy']=='mr09'
        info = p['round023']
        digest = sha256(reader.verified23(p)).hexdigest()
        assert digest == info['sha256']
        msg = json.loads(bridge.realize(json.dumps(cfg)))
        assert msg.get('sha256') == digest, msg.get('error')
        assert msg['seed'] == p['seed'] == cfg['seed']
        assert len(msg['notes']) == len(p['actions'])
        return p
    panel = [
        ('major','Cm','C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',76,71102),
        ('minor','Cm','C3*2 F2:6*2 | Ab2:763*2 G2:853*2',76,71102),
        ('roll','C','C3*4 | F3*4 | G3*4 | C3*4',78,71104),
        ('join6','Dm','D3*4 | Bb2*4 | A2:5#3*4 | D3*4 | F3*4 | G2*4 | A2:5#3*4 | D3*4',80,6),
        ('join1','C','C3*4 | F3*4 | G3*4 | C3*4 | A2*4 | D3*4 | G2*4 | C3*4',80,1),
        ('fresh','G','G2*4 | C3*4 | D3*4 | G2*4',80,220901),
        ('return','Em','E3*4 | C3*4 | B2:5#3*4 | E3*4',80,220902)]
    results = {}
    for name,k,text,bpm,seed in panel:
        for mode,row in prior[name].items():
            cfg = dict(text=text, key=k, bpm=bpm, seed=seed, meter=4, passes=3 if name=='return' else 1,
                       instrument='harpsichord', school='continuo', florid=1, closing='key',
                       timing='auto' if name=='roll' else 'micro', study=dict(mode=mode,event=4))
            p = take(cfg)
            assert p['round023']['sha256']==row['sha256'], (name,mode)
            ct+=1
    results['identical_to_parent'] = ct
    # Preserve the release input contract, including the reporter's selected preset.
    checks = []
    for cfg in samples:
        cfg.pop('study',None)
        cfg.pop('tries',None)
        cfg.pop('silent',None)
        p = take(cfg)
        info = p['round023']
        checks.append({k:info[k] for k in ('seed','instrument','school','florid','omit','mode','sha256')})
    results['preset_controls'] = checks
    bad = dict(cfg,school='unknown')
    try:
        reader.round023(**bad)
    except ValueError:
        pass
    else:
        raise AssertionError('bad school')
    assert take(cfg)['round023']['sha256']==checks[-1]['sha256']
    p['actions'][0]['m']+=1
    try:
        reader.verified23(p)
    except ValueError:
        pass
    else:
        raise AssertionError('modified performance')
    return results


def main():
    script = Path(__file__).resolve()
    root = script.parents[2]
    parser = argparse.ArgumentParser()
    parser.add_argument('player',type=Path)
    parser.add_argument('--site',type=Path,default=root.parent/'cbassuarez.github.io')
    args = parser.parse_args()
    archive = args.player.resolve().with_suffix('.zip')
    bridge = (args.site/'public/labs/continuonet/bridge.py').read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
        manifest = json.loads((folder/'r023/manifest.json').read_bytes())
        actual = {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
                  for p in folder.rglob('*') if p.is_file() and p!=folder/'r023/manifest.json'}
        assert actual==manifest['files'] and manifest['sha256']==sha256(json.dumps(actual,sort_keys=True).encode()).hexdigest()
        assert 'bridge.py' not in actual and not (folder/'mr06').exists()
        (folder/'bridge.py').write_bytes(bridge)
        prior = json.loads((script.parent.parent/'round022/integration.json').read_bytes())['takes']
        bank = json.loads((root/'local/round022/coverage/5c20f7b46386-71102.json').read_bytes())['results']
        samples = [r['config'] for r in bank if r['name'] in ('Descending tetrachord','Chromatic lament','Canarie') and r['phase']=='opening']
        assert len(samples)>=4
        child = subprocess.run([sys.executable,'-IB',script,'--inside'],cwd=folder,check=True,
                               input=json.dumps([prior,samples]),text=True,stdout=subprocess.PIPE)
        report = dict(model=manifest['sha256'],archive=sha256(archive.read_bytes()).hexdigest(),
                      bridge=sha256(bridge).hexdigest(), **json.loads(child.stdout))
        print(report['model'], report['identical_to_parent'], len(report['preset_controls']))
        (script.parent/'parity.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        sys.path.insert(0,os.getcwd())
        print(json.dumps(confirm(*json.load(sys.stdin))))
    else:
        main()
